<script lang="ts">
  import type { Component } from 'svelte';
  import { META, TCOL, TYPE_EFF, TYPES, observeGuideIcons, replaceUiEmojis } from '../lib/assets';
  import { upgradeAppendixTradeCards } from '../lib/guide/editorial-extras';
  import { GUIDE_TO_REF_SET, PARITY_SUBPAGE_SET, REF_PAGE_BY_ID } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';
  import { resilientLazyModule } from '$lib/tasks';
  import DirectorySkeleton from './DirectorySkeleton.svelte';
  import ViewLoadError from './ViewLoadError.svelte';

  const movedGuideSections = META.guideSections.filter((sec) => GUIDE_TO_REF_SET.has(sec.id));

  const ARROW_ANY_RE = /[\u2190-\u2199\u21c4\u21d0-\u21d4\u2794\u279c-\u27a4\u25b2\u25b8\u25bc\u25be]/u;
  const ARROW_RATE_RE = /(\d+(?:\/\d+)?%?)\s*\u2192\s*(\d+(?:\/\d+)?%?)/gu;
  const ARROW_PATH_RE = /\s*\u2192\s*/gu;
  const ARROW_STRIP_RE = /[\u2190-\u2199\u21c4\u21d0-\u21d4\u2794\u279c-\u27a4\u25b2\u25b8\u25bc\u25be]+/gu;

  function parseMasthead(id: string, rawHtml: string): { eyebrow: string; title: string; countBadge: string } | null {
    if (!rawHtml.trim()) {
      return null;
    }
    const clean = replaceUiEmojis(rawHtml);
    const eyebrowMatch = /<div class="sec-eyebrow">([\s\S]*?)<\/div>/i.exec(clean);
    const titleMatch = /<h2[^>]*>([\s\S]*?)<\/h2>/i.exec(clean);
    if (!titleMatch) {
      return null;
    }
    const rawTitle = (titleMatch[1] ?? '').replaceAll(/<[^>]+>/g, '').trim();
    const parenMatch = /\s*\(([^()]+)\)\s*$/.exec(rawTitle);
    const title = parenMatch ? rawTitle.slice(0, parenMatch.index).trim() : rawTitle;
    const refDef = REF_PAGE_BY_ID[id];
    const countBadge = parenMatch?.[1]
      ? parenMatch[1]
          .replace(/^All\s+/i, '')
          .trim()
          .toUpperCase()
      : (refDef?.badge ?? '').toUpperCase();
    const eyebrow = (eyebrowMatch?.[1] ?? '').replaceAll(/<[^>]+>/g, '').trim() || refDef?.badge || 'Reference';
    return { eyebrow, title, countBadge };
  }

  const allRefSections = [...movedGuideSections, ...META.refSections].map((sec) => ({
    ...sec,
    headerHtml: replaceUiEmojis(sec.headerHtml || ''),
    masthead: parseMasthead(sec.id, sec.headerHtml || ''),
  }));

  let activeDef = $derived(appState.activeRefPage ? (REF_PAGE_BY_ID[appState.activeRefPage] ?? null) : null);
  let activeSectionId = $derived(activeDef ? activeDef.sectionId : '');
  let activeParityPage = $derived(PARITY_SUBPAGE_SET.has(appState.activeRefPage) ? appState.activeRefPage : undefined);

  let ReferenceDirectoryComp = $state.raw<Component<{ activePage: 'app-tutors' | 'app-facilities' }> | null>(null);
  let refDirError = $state<{ readonly stale: boolean } | null>(null);

  let needsExtraDirectory = $derived(
    appState.view === 'ref' && (activeSectionId === 'app-tutors' || activeSectionId === 'app-facilities'),
  );

  const referenceDirectoryModule = resilientLazyModule(
    () => import('./ReferenceDirectory.svelte'),
    (mod) => {
      refDirError = null;
      ReferenceDirectoryComp = mod.default;
    },
    {
      isActive: () => needsExtraDirectory,
      onStart: () => {
        refDirError = null;
      },
      onError: (stale) => {
        refDirError = { stale };
      },
    },
  );

  function retryReferenceDirectory(): void {
    refDirError = null;
    void referenceDirectoryModule.load();
  }

  function onRefOnline(): void {
    if (needsExtraDirectory && !ReferenceDirectoryComp && refDirError) {
      retryReferenceDirectory();
    }
  }

  $effect(() => {
    if (needsExtraDirectory && !ReferenceDirectoryComp && !refDirError) {
      void referenceDirectoryModule.load();
    }
  });

  function sanitizeArrowText(raw: string): string {
    if (!ARROW_ANY_RE.test(raw)) {
      return raw;
    }
    let next = raw;
    let prev = '';
    while (next !== prev) {
      prev = next;
      next = next.replaceAll(ARROW_RATE_RE, '$1 to $2');
    }
    next = next.replaceAll(ARROW_PATH_RE, ' / ');
    next = next.replaceAll(ARROW_STRIP_RE, '');
    return next.replaceAll(/\s{2,}/g, ' ');
  }

  function sanitizeRefArrows(root: HTMLElement): void {
    const doc = root.ownerDocument;

    root.querySelectorAll<HTMLElement>('.dex-card-cta').forEach((cta) => {
      if (cta.dataset['edCta'] === '1') {
        return;
      }
      cta.dataset['edCta'] = '1';
      const label = (cta.textContent || 'Encounter moves').replaceAll(ARROW_STRIP_RE, '').trim();
      cta.textContent = '';
      const span = doc.createElement('span');
      span.textContent = label || 'Encounter moves';
      const ic = doc.createElement('span');
      ic.className = 'icon-[lucide--chevron-right] size-3.5 shrink-0';
      ic.setAttribute('aria-hidden', 'true');
      cta.append(span, ic);
    });

    root.querySelectorAll<HTMLElement>('.trc-arr').forEach((arr) => {
      if (arr.dataset['edSwap'] === '1') {
        return;
      }
      arr.dataset['edSwap'] = '1';
      arr.textContent = '';
      arr.setAttribute('aria-label', 'Trade for');
      const ic = doc.createElement('span');
      ic.className = 'icon-[lucide--arrow-left-right] size-3.5 shrink-0';
      ic.setAttribute('aria-hidden', 'true');
      arr.append(ic);
    });

    root.querySelectorAll<HTMLElement>('#app-natures th.nat-minus-hdr, #app-natures th.nat-plus-hdr').forEach((th) => {
      const txt = th.textContent || '';
      if (ARROW_ANY_RE.test(txt)) {
        th.textContent = txt.replaceAll(ARROW_STRIP_RE, '').trim();
      }
    });

    const walker = doc.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node = walker.nextNode();
    while (node) {
      const val = node.nodeValue || '';
      if (val && ARROW_ANY_RE.test(val)) {
        const parentEl = node.parentElement;
        if (!parentEl?.closest('.tc-corner')) {
          node.nodeValue = sanitizeArrowText(val);
        }
      }
      node = walker.nextNode();
    }
  }

  function annotateDuplicateLegendsIn(node: HTMLElement): void {
    const cards = [...node.querySelectorAll<HTMLElement>('.leg-dex-card[data-dex]')];
    if (!cards.length) {
      return;
    }
    const byDex = new Map<string, HTMLElement[]>();
    for (const card of cards) {
      const dex = card.dataset['dex'];
      if (!dex) {
        continue;
      }
      const list = byDex.get(dex) ?? [];
      list.push(card);
      byDex.set(dex, list);
    }
    for (const group of byDex.values()) {
      if (group.length < 2) {
        continue;
      }
      const parsed: Array<{ el: HTMLElement; lv: number; desc: string }> = [];
      const lvs = new Set<number>();
      for (const el of group) {
        const lvTxt = el.querySelector('.gp-lv-pill')?.textContent || el.dataset['staticLv'] || '';
        const lv = Number(lvTxt.replaceAll(/\D+/g, '')) || 0;
        const desc = (
          el.querySelector('.dex-desc-snip, .gp-tips-sum')?.textContent ||
          el.dataset['q'] ||
          ''
        ).toLowerCase();
        parsed.push({ el, lv, desc });
        if (lv > 0) {
          lvs.add(lv);
        }
      }
      if (lvs.size < 2) {
        continue;
      }
      const minLv = Math.min(...lvs);
      const maxLv = Math.max(...lvs);
      for (const item of parsed) {
        const nm = item.el.querySelector('.dex-nm, .gp-hero-nm');
        if (!nm || item.el.querySelector('.leg-mode-badge')) {
          continue;
        }
        const badge = document.createElement('span');
        const isChallenge = item.desc.includes('challenge');
        const isRespawn = !isChallenge && item.lv === maxLv && item.lv > minLv;
        badge.className = `leg-mode-badge ${isChallenge ? 'is-challenge' : isRespawn ? 'is-respawn' : 'is-normal'}`;
        badge.textContent = isChallenge ? 'Challenge' : isRespawn ? 'Respawn' : 'Normal';
        nm.append(badge);
      }
    }
  }

  function deduplicateSchoolNatures(node: HTMLElement): void {
    const natCard = node.querySelector<HTMLElement>('#ts-natures');
    if (!natCard) {
      return;
    }
    const dupShell = natCard.querySelector<HTMLElement>('.nat-shell');
    if (!dupShell || natCard.querySelector('.ts-nat-bridge')) {
      return;
    }
    const doc = node.ownerDocument;
    const bridge = doc.createElement('div');
    bridge.className = 'ts-nat-bridge';

    const copy = doc.createElement('div');
    copy.className = 'ts-nat-bridge-copy';
    const kicker = doc.createElement('div');
    kicker.className = 'ts-nat-bridge-kicker';
    kicker.textContent = 'Appendix I · Unified Reference';
    const title = doc.createElement('div');
    title.className = 'ts-nat-bridge-ttl';
    title.textContent = 'Complete Interactive 25-Nature Matrix';
    const desc = doc.createElement('p');
    desc.className = 'ts-nat-bridge-desc';
    desc.textContent =
      'Inspect every +10% and -10% stat combination with click-to-inspect readouts in one unified table.';
    copy.append(kicker, title, desc);

    const btn = doc.createElement('button');
    btn.type = 'button';
    btn.className = 'ts-nat-jump-btn';
    const btnLbl = doc.createElement('span');
    btnLbl.textContent = 'Open Interactive 25-Nature Matrix';
    const btnIc = doc.createElement('span');
    btnIc.className = 'icon-[lucide--arrow-right] size-3.5 shrink-0';
    btnIc.setAttribute('aria-hidden', 'true');
    btn.append(btnLbl, btnIc);
    btn.addEventListener('click', () => {
      const win = window as { setGuideView?: (view: string, target?: string) => void };
      if (typeof win.setGuideView === 'function') {
        win.setGuideView('ref', 'app-natures');
      }
    });

    bridge.append(copy, btn);
    dupShell.replaceWith(bridge);
  }

  function renderTypeSummary(summaryEl: HTMLElement, mode: 'atk' | 'def', ti: number): void {
    const doc = summaryEl.ownerDocument;
    const typeName = TYPES[ti] ?? '';
    if (!typeName) {
      return;
    }
    const superEff: Array<number> = [];
    const resisted: Array<number> = [];
    const immune: Array<number> = [];

    for (let i = 0; i < TYPES.length; i++) {
      const mult = mode === 'atk' ? (TYPE_EFF[ti]?.[i] ?? 1) : (TYPE_EFF[i]?.[ti] ?? 1);
      if (mult >= 2) {
        superEff.push(i);
      } else if (mult === 0) {
        immune.push(i);
      } else if (mult < 1) {
        resisted.push(i);
      }
    }

    summaryEl.textContent = '';

    const head = doc.createElement('div');
    head.className = 'tc-sum-head';
    const typeChip = doc.createElement('span');
    typeChip.className = 'tpill';
    typeChip.style.background = TCOL[ti] ?? '#52525b';
    typeChip.textContent = typeName;
    const role = doc.createElement('span');
    role.className = 'tc-sum-role';
    role.textContent = mode === 'atk' ? 'Attacking Matchups' : 'Defending Matchups';
    head.append(typeChip, role);

    const groups = doc.createElement('div');
    groups.className = 'tc-sum-groups';

    const specs: ReadonlyArray<{ label: string; cls: string; list: Array<number> }> =
      mode === 'atk'
        ? [
            { label: '2× Super', cls: 'is-good', list: superEff },
            { label: '½× Not Very', cls: 'is-bad', list: resisted },
            { label: '0× No Effect', cls: 'is-zero', list: immune },
          ]
        : [
            { label: '2× Weak To', cls: 'is-bad', list: superEff },
            { label: '½× Resists', cls: 'is-good', list: resisted },
            { label: '0× Immune', cls: 'is-zero', list: immune },
          ];

    for (const grp of specs) {
      const cell = doc.createElement('div');
      cell.className = 'tc-sum-cell';
      const lbl = doc.createElement('span');
      lbl.className = `tc-sum-lbl ${grp.cls}`;
      lbl.textContent = `${grp.label} (${grp.list.length})`;
      const chips = doc.createElement('div');
      chips.className = 'tc-sum-chips';
      if (grp.list.length === 0) {
        const none = doc.createElement('span');
        none.className = 'tc-sum-none';
        none.textContent = 'None';
        chips.append(none);
      } else {
        for (const idx of grp.list) {
          const pill = doc.createElement('span');
          pill.className = 'tpill';
          pill.style.background = TCOL[idx] ?? '#52525b';
          pill.textContent = TYPES[idx] ?? '';
          chips.append(pill);
        }
      }
      cell.append(lbl, chips);
      groups.append(cell);
    }

    summaryEl.append(head, groups);
  }

  function enhanceTypeChart(node: HTMLElement): void {
    const tbl = node.querySelector<HTMLElement>('#type-chart');
    const wrap = tbl?.closest<HTMLElement>('.tc-wrap');
    if (!tbl || !wrap) {
      return;
    }
    const doc = node.ownerDocument;

    const corner = tbl.querySelector<HTMLElement>('th.tc-corner');
    if (corner && corner.dataset['edCorner'] !== '1') {
      corner.dataset['edCorner'] = '1';
      corner.textContent = '';
      const row1 = doc.createElement('span');
      row1.className = 'tc-axis-line';
      row1.innerHTML = '<span>ATK</span><span class="icon-[lucide--arrow-down] size-2.5" aria-hidden="true"></span>';
      const row2 = doc.createElement('span');
      row2.className = 'tc-axis-line';
      row2.innerHTML = '<span>DEF</span><span class="icon-[lucide--arrow-right] size-2.5" aria-hidden="true"></span>';
      corner.append(row1, row2);
    }

    if (wrap.parentElement?.classList.contains('tc-plate')) {
      return;
    }

    const plate = doc.createElement('div');
    plate.className = 'tc-plate';

    const bar = doc.createElement('div');
    bar.className = 'tc-bar';

    const legend = doc.createElement('div');
    legend.className = 'tc-legend';
    for (const [badge, cls, label] of [
      ['2×', 'is-2x', 'Super Effective'],
      ['½×', 'is-half', 'Resisted'],
      ['0×', 'is-0x', 'Immune'],
    ] as const) {
      const item = doc.createElement('span');
      item.className = 'tc-leg-item';
      const sw = doc.createElement('span');
      sw.className = `tc-leg-sw ${cls}`;
      sw.textContent = badge;
      const txt = doc.createElement('span');
      txt.textContent = label;
      item.append(sw, txt);
      legend.append(item);
    }

    const status = doc.createElement('div');
    status.className = 'tc-bar-status';
    status.textContent = 'Click any row (ATK) or column (DEF) header to inspect';
    bar.append(legend, status);

    const summary = doc.createElement('div');
    summary.className = 'tc-summary';
    const defaultHint = doc.createElement('div');
    defaultHint.className = 'tc-sum-empty';
    defaultHint.textContent =
      'Select any Attacking row or Defending column in the 18×18 matrix to view its complete offensive or defensive breakdown.';
    summary.append(defaultHint);

    wrap.before(plate);
    plate.append(bar, wrap, summary);

    if (tbl.dataset['edTcBound'] !== '1') {
      tbl.dataset['edTcBound'] = '1';
      tbl.addEventListener('click', (ev) => {
        const target = ev.target as HTMLElement | null;
        const th = target?.closest<HTMLElement>('th.tc-row, th.tc-col');
        if (!th) {
          return;
        }
        const ti = Number.parseInt(th.dataset['ti'] || '', 10);
        if (!Number.isFinite(ti) || !TYPES[ti]) {
          return;
        }
        const isRow = th.classList.contains('tc-row');
        // engine-renderers toggles .tc-hi synchronously in the same click phase; read on next microtask.
        queueMicrotask(() => {
          if (th.classList.contains('tc-hi')) {
            status.textContent = `${TYPES[ti]} · ${isRow ? 'Attacking' : 'Defending'}`;
            renderTypeSummary(summary, isRow ? 'atk' : 'def', ti);
          } else {
            status.textContent = 'Click any row (ATK) or column (DEF) header to inspect';
            summary.textContent = '';
            summary.append(defaultHint.cloneNode(true));
          }
        });
      });
    }
  }

  function groupFilterBarPills(root: HTMLElement): void {
    for (const bar of root.querySelectorAll<HTMLElement>('.filter-bar')) {
      if (bar.querySelector(':scope > .fb-pills')) {
        continue;
      }
      const pills = [...bar.querySelectorAll<HTMLElement>(':scope > .pill-toggle')];
      if (!pills.length) {
        continue;
      }
      const rail = bar.ownerDocument.createElement('div');
      rail.className = 'fb-pills';
      const firstPill = pills[0];
      if (firstPill) {
        firstPill.before(rail);
      }
      for (const pill of pills) {
        rail.append(pill);
      }
    }
  }

  function enhanceReferenceView(root: HTMLElement) {
    let scheduled = false;
    const run = () => {
      scheduled = false;
      sanitizeRefArrows(root);
      groupFilterBarPills(root);
      const legends = root.querySelector<HTMLElement>('#app-legends');
      if (legends) {
        annotateDuplicateLegendsIn(legends);
      }
      const trades = root.querySelector<HTMLElement>('#app-trades');
      if (trades) {
        upgradeAppendixTradeCards(trades);
      }
      const school = root.querySelector<HTMLElement>('#trainers-school');
      if (school) {
        deduplicateSchoolNatures(school);
      }
      const chart = root.querySelector<HTMLElement>('#type-chart-sec');
      if (chart) {
        enhanceTypeChart(chart);
      }
    };
    const schedule = () => {
      if (scheduled) {
        return;
      }
      scheduled = true;
      queueMicrotask(run);
    };
    run();
    const obs = new MutationObserver(schedule);
    obs.observe(root, { childList: true, subtree: true });
    return () => obs.disconnect();
  }
</script>

<svelte:window ononline={onRefOnline} />

<div id="view-ref" {@attach observeGuideIcons} {@attach enhanceReferenceView} hidden={appState.view !== 'ref'}>
  {#each allRefSections as sec (sec.id)}
    <section
      id={sec.id}
      class={sec.className}
      style={sec.style || undefined}
      data-chunk={sec.chunkUrl}
      data-parity-page={sec.id === 'app-parity-ref' ? activeParityPage : undefined}
      hidden={!appState.activeRefPage || activeSectionId !== sec.id}
    >
      {#if sec.masthead}
        <header class="sec-hdr ed-app-masthead border-b border-border pb-3.5 mb-4">
          <div class="flex flex-wrap items-center justify-between gap-2 mb-1.5">
            <div
              class="sec-eyebrow font-mono text-[10.5px] font-bold tracking-[0.14em] uppercase text-milestone-fg m-0"
            >
              {sec.masthead.eyebrow}
            </div>
            {#if sec.masthead.countBadge}
              <span
                class="ed-app-badge inline-flex items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] px-2 py-0.5 font-mono text-[10.5px] font-bold uppercase tracking-[0.1em] text-muted-foreground tabular-nums"
              >
                {sec.masthead.countBadge}
              </span>
            {/if}
          </div>
          <h2 class="ed-app-title m-0 text-foreground">{@html sec.masthead.title}</h2>
        </header>
      {:else}
        {@html sec.headerHtml}
      {/if}
      <div class="sec-skel" aria-busy="true" aria-label="Loading reference section"></div>
    </section>
  {/each}

  {#if needsExtraDirectory}
    {#if ReferenceDirectoryComp}
      <ReferenceDirectoryComp activePage={activeSectionId as 'app-tutors' | 'app-facilities'} />
    {:else if refDirError}
      <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">
        <ViewLoadError stale={refDirError.stale} onRetry={retryReferenceDirectory} />
      </div>
    {:else}
      <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">
        <DirectorySkeleton label="Loading reference directory" cards />
      </div>
    {/if}
  {/if}
</div>

<style>
  /* Dedicated single-route Reference pages: zero bottom border so Footer never gets a double border */
  :global(#view-ref > section),
  :global(#view-ref .appendix),
  :global(#view-ref .ctl-sec),
  :global(#view-ref .handbook),
  :global(#view-ref .ts-section) {
    padding-top: 12px !important;
    border-bottom: 0 !important;
    background: transparent !important;
  }

  /* Publication Appendix Masthead across every chunked & parity Reference section */
  .ed-app-masthead {
    display: block !important;
  }

  .ed-app-title,
  :global(#view-ref > section > h2),
  :global(#view-ref .rp-hdr h3) {
    font-family: var(--font-display) !important;
    font-variation-settings:
      'opsz' 72,
      'wght' 750,
      'SOFT' 0,
      'WONK' 0 !important;
    font-size: clamp(1.5rem, 2.5vw, 1.98rem) !important;
    font-weight: 750 !important;
    line-height: 1.08 !important;
    letter-spacing: -0.028em !important;
    color: var(--foreground) !important;
  }

  :global(#view-ref > section > .sec-eyebrow) {
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--milestone-fg);
    margin-bottom: 6px;
  }

  :global(#view-ref > section > p),
  :global(#view-ref .rp-hdr p),
  :global(#view-ref .sec-sub),
  :global(#view-ref .ctl-lead) {
    color: var(--muted-foreground) !important;
    font-size: 13.5px !important;
    font-weight: 450 !important;
    line-height: 1.55 !important;
    max-width: 74ch;
  }

  /* =========================================================================
     1. UNIFIED OBSIDIAN V2 SWISS HAIRLINE FILTER BARS & PILL TOGGLES
     ========================================================================= */
  :global(#view-ref .filter-bar) {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    width: 100%;
    padding: 10px;
    margin-bottom: 14px;
    border-radius: 8px !important;
    border: 1px solid var(--border) !important;
    background: var(--card) !important;
    box-shadow: none !important;
    box-sizing: border-box;
  }

  :global(#view-ref .filter-bar input[type='search']),
  :global(#view-ref .filter-bar input),
  :global(#view-ref .filter-bar select) {
    flex: 1 1 240px;
    min-width: 0;
    max-width: none !important;
    height: 32px !important;
    min-height: 32px !important;
    padding: 0 12px !important;
    border-radius: 6px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--foreground) !important;
    font-size: 12.5px !important;
    box-shadow: none !important;
  }

  :global(#view-ref .filter-bar select) {
    flex: 0 0 auto;
    width: auto;
  }

  :global(#view-ref .filter-bar input:focus),
  :global(#view-ref .filter-bar select:focus) {
    border-color: var(--primary) !important;
    outline: none !important;
    box-shadow: none !important;
  }

  :global(#view-ref .pill-toggle) {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 5px;
    flex: 0 0 auto;
    white-space: nowrap;
    height: 30px !important;
    min-height: 30px !important;
    padding: 0 10px !important;
    border-radius: 6px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    background-image: none !important;
    color: var(--muted-foreground) !important;
    font-size: 11.5px !important;
    font-weight: 500 !important;
    box-shadow: none !important;
    transition:
      background-color 140ms ease,
      color 140ms ease,
      border-color 140ms ease;
  }

  :global(#view-ref .pill-toggle:hover) {
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
    border-color: var(--border) !important;
  }

  :global(#view-ref .filter-bar .fb-pills) {
    display: flex;
    flex-wrap: nowrap;
    align-items: center;
    gap: 5px;
    min-width: 0;
    max-width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    scrollbar-width: none;
  }

  :global(#view-ref .filter-bar .fb-pills::-webkit-scrollbar) {
    display: none;
  }

  :global(#view-ref .pill-toggle.active) {
    background: var(--surface-elevated) !important;
    background-image: none !important;
    color: var(--foreground) !important;
    border-color: var(--primary) !important;
    box-shadow: inset 0 -2px 0 var(--primary) !important;
  }

  @media (max-width: 1024px) {
    :global(#view-ref .filter-bar) {
      flex-direction: column;
      align-items: stretch;
      gap: 8px;
      padding: 8px;
    }

    :global(#view-ref .filter-bar input[type='search']),
    :global(#view-ref .filter-bar input) {
      flex: 0 0 auto;
      width: 100%;
    }

    :global(#view-ref .filter-bar select) {
      flex: 0 0 auto;
      width: 100%;
    }

    :global(#view-ref .filter-bar .fb-pills) {
      width: 100%;
      gap: 6px;
      padding-bottom: 1px;
    }
  }

  @media (max-width: 640px) {
    :global(#view-ref .filter-bar input[type='search']),
    :global(#view-ref .filter-bar input),
    :global(#view-ref .filter-bar select) {
      height: 36px !important;
      min-height: 36px !important;
      padding: 0 11px !important;
      font-size: 16px !important;
    }

    :global(#view-ref .filter-bar .pill-toggle) {
      height: 32px !important;
      min-height: 32px !important;
      padding: 0 11px !important;
      font-size: 12px !important;
    }
  }

  /* =========================================================================
     2. APPENDIX E: FULL-WIDTH LEGENDARY PLATES (UNIFIED .v2-leg-host SPREAD)
     ========================================================================= */
  :global(#view-ref #leg-grid) {
    display: grid !important;
    grid-template-columns: minmax(0, 1fr) !important;
    gap: 18px !important;
  }

  :global(#view-ref .leg-dex-card.v2-leg-host) {
    position: relative;
    overflow: hidden;
    border: 1px solid var(--border) !important;
    border-radius: 6px !important;
    background: var(--card) !important;
    background-image: none !important;
    box-shadow: none !important;
    margin: 0 !important;
    padding: 0 !important;
    gap: 0 !important;
    height: auto !important;
    min-height: 0 !important;
    cursor: pointer;
    content-visibility: auto !important;
    contain-intrinsic-block-size: auto 420px !important;
  }

  :global(#view-ref .leg-dex-card.v2-leg-host:nth-child(-n + 4)) {
    content-visibility: visible !important;
    contain-intrinsic-block-size: auto !important;
  }

  :global(#view-ref .leg-dex-card.v2-leg-host:hover) {
    border-color: color-mix(in oklch, var(--leg-accent, var(--primary)) 65%, var(--border)) !important;
    box-shadow: none !important;
  }

  :global(#view-ref .leg-dex-card.v2-leg-host::before) {
    display: none !important;
    content: none !important;
  }

  :global(#view-ref .leg-dex-card.v2-leg-host > .v2-leg-plate > .v2-leg-top-rule),
  :global(.v2-leg-plate > .v2-leg-top-rule) {
    height: 2px !important;
    background: var(--leg-accent, var(--primary)) !important;
    background-image: none !important;
  }

  :global(#view-ref .leg-dex-card.v2-leg-host .gp-ab-line b) {
    color: var(--foreground) !important;
  }

  :global(#view-ref .leg-dex-card.v2-leg-host .gp-col-left > .encounter-moves) {
    border-top: 1px solid var(--border) !important;
  }

  :global(#view-ref .leg-dex-card.v2-leg-host:hover .dex-card-cta) {
    text-decoration: underline;
    text-underline-offset: 2px;
  }

  /* =========================================================================
     3. APPENDIX F: IN-GAME TRADES COMPENDIUM (UNIFIED .v2-trade-plate DESIGN)
     ========================================================================= */
  :global(#view-ref .trc-grid) {
    display: grid !important;
    grid-template-columns: minmax(0, 1fr) !important;
    gap: 18px !important;
  }

  :global(#view-ref .trc-card.v2-trade-plate .trc-any-badge) {
    display: grid;
    place-items: center;
    width: 64px !important;
    height: 64px !important;
    flex-shrink: 0;
    border-radius: 8px;
    border: 1px dashed var(--border);
    background: var(--surface-elevated);
  }

  :global(#view-ref .trc-card.v2-trade-plate .trc-any-badge img) {
    width: 28px !important;
    height: 28px !important;
    object-fit: contain;
    image-rendering: pixelated;
  }

  :global(#view-ref .trc-card.v2-trade-plate .trc-mon-info) {
    min-width: 0;
  }

  :global(#view-ref .trc-card.v2-trade-plate .gp-hero-nm) {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    font-size: 16px;
    font-weight: 800;
    line-height: 1.2;
    color: var(--foreground);
  }

  :global(#view-ref .trc-card.v2-trade-plate .gp-hero-nm b) {
    font-weight: 800;
  }

  :global(#view-ref .trc-card.v2-trade-plate .v2-trade-meta-line .clk-inline) {
    cursor: pointer;
  }

  :global(#view-ref .trc-card.v2-trade-plate .v2-trade-meta-line .clk-inline:hover) {
    color: var(--milestone-fg);
    text-decoration: underline;
    text-underline-offset: 2px;
  }

  /* =========================================================================
     4. APPENDIX B: HIDDEN GROTTOS COMPENDIUM (FLUSH SWISS HAIRLINE PLATES)
     ========================================================================= */
  :global(#view-ref .grotto-grid) {
    gap: 14px !important;
  }

  :global(#view-ref .grotto-card) {
    padding: 0 !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    background: var(--card) !important;
    box-shadow: none !important;
    overflow: hidden !important;
  }

  :global(#view-ref .grotto-card > .gr-hdr) {
    position: static !important;
    margin: 0 !important;
    padding: 10px 14px !important;
    background: color-mix(in oklch, var(--surface-elevated) 65%, var(--card)) !important;
    background-image: none !important;
    border-bottom: 1px solid var(--border) !important;
    box-shadow: none !important;
  }

  :global(#view-ref .gr-badge) {
    display: inline-flex !important;
    align-items: center !important;
    gap: 4px !important;
    padding: 2px 7px !important;
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    font-weight: 700 !important;
  }

  :global(#view-ref .gr-loc) {
    color: var(--foreground) !important;
    font-weight: 700 !important;
    font-size: 13px !important;
  }

  :global(#view-ref .gr-map) {
    height: 26px !important;
    padding: 0 8px !important;
    border-radius: 6px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--foreground) !important;
    font-size: 11px !important;
    font-weight: 600 !important;
    box-shadow: none !important;
  }

  :global(#view-ref .gr-map:hover) {
    border-color: var(--primary) !important;
    background: var(--surface-elevated) !important;
  }

  :global(#view-ref .gr-lv) {
    padding: 2px 7px !important;
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--muted-foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    font-weight: 700 !important;
    font-variant-numeric: tabular-nums;
  }

  :global(#view-ref .gr-body) {
    padding: 0 !important;
    gap: 0 !important;
    display: flex !important;
    flex-direction: column !important;
  }

  :global(#view-ref .gr-mons) {
    display: grid !important;
    grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
    gap: 0 !important;
    background: var(--card) !important;
    border-bottom: 0 !important;
    padding: 0 !important;
    margin: 0 -1px 0 0 !important;
  }

  :global(#view-ref .gr-mon) {
    position: relative;
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    box-shadow:
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
    padding: 12px 8px 10px !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    text-align: center !important;
    gap: 2px !important;
  }

  :global(#view-ref .gr-mon:hover) {
    background: var(--surface-elevated) !important;
  }

  :global(#view-ref .gr-mon-spr) {
    width: 48px !important;
    height: 48px !important;
    object-fit: contain !important;
    background: transparent !important;
    border: 0 !important;
  }

  :global(#view-ref .gr-mon-nm) {
    color: var(--foreground) !important;
    font-size: 12px !important;
    font-weight: 700 !important;
  }

  :global(#view-ref .gr-mon-ha) {
    color: var(--violet-fg) !important;
    font-size: 10px !important;
    font-weight: 600 !important;
  }

  :global(#view-ref .gr-rate) {
    position: absolute;
    top: 6px;
    right: 6px;
    padding: 1px 5px !important;
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    font-family: var(--font-mono) !important;
    font-size: 9px !important;
    font-weight: 700 !important;
    font-variant-numeric: tabular-nums;
    color: var(--muted-foreground) !important;
  }

  :global(#view-ref .gr-rate.gr-rate-rare) {
    color: var(--warning-fg) !important;
    border-color: color-mix(in oklch, var(--warning-border) 45%, var(--border)) !important;
  }

  :global(#view-ref .gr-rate.gr-rate-mid) {
    color: var(--info-fg) !important;
    border-color: color-mix(in oklch, var(--info-border) 45%, var(--border)) !important;
  }

  :global(#view-ref .gr-rate.gr-rate-com) {
    color: var(--success-fg) !important;
    border-color: color-mix(in oklch, var(--success-border) 45%, var(--border)) !important;
  }

  :global(#view-ref .gr-loot-grid) {
    position: relative;
    display: grid !important;
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 1px !important;
    background: var(--border) !important;
    border-top: 1px solid var(--border) !important;
    padding: 0 !important;
    margin: -1px 0 0 0 !important;
  }

  @media (max-width: 560px) {
    :global(#view-ref .gr-loot-grid) {
      grid-template-columns: minmax(0, 1fr) !important;
    }
  }

  :global(#view-ref .gr-loot-box) {
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    padding: 10px 12px !important;
    gap: 7px !important;
  }

  :global(#view-ref .gr-loot-lbl) {
    font-family: var(--font-mono) !important;
    font-size: 9.5px !important;
    font-weight: 700 !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
    color: var(--muted-foreground) !important;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }

  :global(#view-ref .gr-it) {
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
    padding: 2px 7px !important;
    font-size: 11px !important;
    font-weight: 500 !important;
  }

  :global(#view-ref .gr-it:hover) {
    border-color: var(--primary) !important;
  }

  /* =========================================================================
     5. APPENDIX G: MEGA STONES & KEY ITEMS (FLUSH 3-COL HAIRLINE DIRECTORY)
     ========================================================================= */
  :global(#view-ref .ki-grid) {
    display: grid !important;
    grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
    gap: 0 !important;
    background: var(--card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    overflow: hidden !important;
  }

  @media (max-width: 1024px) {
    :global(#view-ref .ki-grid) {
      grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    }
  }

  @media (max-width: 640px) {
    :global(#view-ref .ki-grid) {
      grid-template-columns: minmax(0, 1fr) !important;
    }
  }

  :global(#view-ref .ki-grid .ki-card) {
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    padding: 14px 16px !important;
    gap: 8px !important;
    box-shadow:
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
  }

  :global(#view-ref .ki-grid .ki-card:hover) {
    background: var(--surface-elevated) !important;
  }

  :global(#view-ref .ki-nm) {
    color: var(--foreground) !important;
    font-size: 13px !important;
    font-weight: 700 !important;
  }

  :global(#view-ref .ki-tags) {
    gap: 6px !important;
    flex-wrap: wrap !important;
  }

  :global(#view-ref .ki-tags .pill) {
    border-radius: 4px !important;
    padding: 2px 6px !important;
    font-family: var(--font-mono) !important;
    font-size: 9.5px !important;
    font-weight: 700 !important;
    letter-spacing: 0.06em !important;
    border: 1px solid var(--border) !important;
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
  }

  :global(#view-ref .ki-req) {
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--muted-foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    font-weight: 600 !important;
    padding: 2px 7px !important;
  }

  :global(#view-ref .ki-where) {
    height: auto !important;
    color: var(--muted-foreground) !important;
    font-size: 11.5px !important;
    line-height: 1.45 !important;
  }

  /* =========================================================================
     6. APPENDIX C: POKEMART & SHOP DIRECTORY (FLUSH MULTI-COLUMN HAIRLINE GRID)
     ========================================================================= */
  :global(#view-ref .mart-dir-grid) {
    gap: 14px !important;
  }

  :global(#view-ref .mart-dir-card) {
    padding: 0 !important;
    gap: 0 !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    background: var(--card) !important;
    box-shadow: none !important;
    overflow: hidden !important;
  }

  :global(#view-ref .mart-dir-hdr) {
    padding: 12px 16px !important;
    border-bottom: 1px solid var(--border) !important;
    background: color-mix(in oklch, var(--surface-elevated) 60%, var(--card)) !important;
    align-items: center !important;
  }

  :global(#view-ref .mart-dir-hdr .pill) {
    border-radius: 4px !important;
    padding: 2px 7px !important;
    font-family: var(--font-mono) !important;
    font-size: 9.5px !important;
    font-weight: 700 !important;
    letter-spacing: 0.06em !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--foreground) !important;
  }

  :global(#view-ref .mart-dir-ttl) {
    color: var(--foreground) !important;
    font-size: 14px !important;
    font-weight: 750 !important;
  }

  :global(#view-ref .mart-dir-sub) {
    color: var(--muted-foreground) !important;
    font-size: 11.5px !important;
  }

  :global(#view-ref .mart-dir-map) {
    height: 26px !important;
    padding: 0 9px !important;
    border-radius: 6px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--foreground) !important;
    font-size: 11px !important;
    font-weight: 600 !important;
    box-shadow: none !important;
  }

  :global(#view-ref .mart-dir-map:hover) {
    border-color: var(--primary) !important;
    background: var(--surface-elevated) !important;
  }

  :global(#view-ref .mart-dir-cnt) {
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--muted-foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    font-weight: 700 !important;
    font-variant-numeric: tabular-nums;
    padding: 3px 8px !important;
  }

  :global(#view-ref .mart-dir-items) {
    display: grid !important;
    grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
    gap: 0 !important;
    background: var(--card) !important;
    margin-right: -1px !important;
    margin-bottom: -1px !important;
  }

  @media (max-width: 1120px) {
    :global(#view-ref .mart-dir-items) {
      grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
    }
  }

  @media (max-width: 780px) {
    :global(#view-ref .mart-dir-items) {
      grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    }
  }

  @media (max-width: 480px) {
    :global(#view-ref .mart-dir-items) {
      grid-template-columns: minmax(0, 1fr) !important;
    }
  }

  :global(#view-ref .mart-dir-item) {
    display: flex !important;
    align-items: center !important;
    gap: 7px !important;
    min-width: 0;
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    padding: 8px 12px !important;
    font-size: 12px !important;
    color: var(--foreground) !important;
    box-shadow:
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
  }

  :global(#view-ref .mart-dir-item:hover) {
    background: var(--surface-elevated) !important;
  }

  :global(#view-ref .mart-dir-item.is-match) {
    background: color-mix(in oklch, var(--primary) 12%, var(--card)) !important;
    box-shadow:
      inset 2px 0 0 var(--primary),
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
  }

  :global(#view-ref .mart-dir-item .it-ic) {
    width: 16px !important;
    height: 16px !important;
    flex-shrink: 0;
  }

  :global(#view-ref .mart-dir-nm) {
    color: var(--foreground) !important;
    font-weight: 600 !important;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  :global(#view-ref .mart-dir-mv) {
    color: var(--muted-foreground) !important;
    font-size: 11px !important;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  :global(#view-ref .mart-dir-pr) {
    margin-left: auto !important;
    font-family: var(--font-mono) !important;
    font-style: normal !important;
    font-size: 11.5px !important;
    font-weight: 700 !important;
    font-variant-numeric: tabular-nums;
    color: var(--success-fg) !important;
    white-space: nowrap;
    flex-shrink: 0;
  }

  /* =========================================================================
     7. APPENDIX I: WILD HELD ITEMS (FIXED 36px SEARCH!), SHINY ODDS & 25-NATURE MATRIX
     ========================================================================= */
  :global(#view-ref .ref-parity-card) {
    border: 1px solid var(--border) !important;
    background: var(--card) !important;
    border-radius: 8px !important;
    padding: 0 !important;
    margin: 0 0 18px !important;
    overflow: hidden !important;
    box-shadow: none !important;
  }

  :global(#view-ref .rp-hdr) {
    position: static !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: stretch !important;
    gap: 10px !important;
    margin: 0 !important;
    padding: 16px 18px 14px !important;
    background: var(--card) !important;
    border-bottom: 1px solid var(--border) !important;
    box-shadow: none !important;
  }

  :global(#view-ref .rp-hdr h3) {
    margin: 0 0 4px !important;
    display: flex;
    align-items: center;
    gap: 8px;
  }

  /* CRITICAL FIX: In column flex .rp-hdr, flex-basis must NEVER set height! Lock cleanly to 36px. */
  :global(#view-ref .rp-hdr .rp-search) {
    flex: 0 0 auto !important;
    width: 100% !important;
    max-width: none !important;
    min-width: 0 !important;
    height: 36px !important;
    min-height: 36px !important;
    max-height: 36px !important;
    padding: 0 12px !important;
    border-radius: 6px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--foreground) !important;
    font-size: 12.5px !important;
    box-shadow: none !important;
  }

  :global(#view-ref .rp-hdr .rp-search:focus) {
    border-color: var(--primary) !important;
    outline: none !important;
  }

  :global(#view-ref .ref-parity-card .tbl-scroll) {
    border: 0 !important;
    border-radius: 0 !important;
    background: transparent !important;
    overflow-x: auto;
  }

  :global(#view-ref .wh-mon-chip) {
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
    padding: 2px 7px !important;
    font-size: 11.5px !important;
    box-shadow: none !important;
  }

  :global(#view-ref .wh-mon-chip:hover) {
    border-color: var(--primary) !important;
  }

  :global(#view-ref .wh-pct) {
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    color: var(--success-fg) !important;
  }

  :global(#view-ref .nat-readout) {
    align-self: flex-start;
    border-radius: 6px !important;
    border: 1px solid var(--border) !important;
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
    padding: 6px 12px !important;
    font-family: var(--font-mono) !important;
    font-size: 11.5px !important;
    font-weight: 600 !important;
    box-shadow: none !important;
  }

  :global(#view-ref .nat-tbl) {
    border: 0 !important;
    border-radius: 0 !important;
    border-collapse: collapse !important;
    width: 100% !important;
    background: var(--card) !important;
  }

  :global(#view-ref .nat-tbl th.nat-corner) {
    display: table-cell !important;
    width: auto !important;
    vertical-align: middle !important;
    text-align: left !important;
    padding: 10px 12px !important;
    background: var(--surface-elevated) !important;
    color: var(--muted-foreground) !important;
    border-bottom: 1px solid var(--border) !important;
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    font-weight: 700 !important;
    letter-spacing: 0.06em !important;
    white-space: nowrap !important;
  }

  :global(#view-ref .nat-tbl th.nat-minus-hdr) {
    background: color-mix(in oklch, #ef4444 7%, var(--surface-elevated)) !important;
    border-top: 2px solid color-mix(in oklch, #ef4444 65%, var(--border)) !important;
    border-left: 1px solid var(--border) !important;
    border-bottom: 1px solid var(--border) !important;
    color: #b91c1c !important;
    font-family: var(--font-mono) !important;
    font-size: 10.5px !important;
    font-weight: 700 !important;
    padding: 10px 8px !important;
  }

  :global(html[data-theme='dark'] #view-ref .nat-tbl th.nat-minus-hdr) {
    color: #fca5a5 !important;
  }

  :global(#view-ref .nat-tbl th.nat-plus-hdr) {
    background: color-mix(in oklch, #10b981 7%, var(--surface-elevated)) !important;
    border-left: 2px solid color-mix(in oklch, #10b981 65%, var(--border)) !important;
    border-bottom: 1px solid var(--border) !important;
    color: #047857 !important;
    font-family: var(--font-mono) !important;
    font-size: 10.5px !important;
    font-weight: 700 !important;
    padding: 10px 12px !important;
  }

  :global(html[data-theme='dark'] #view-ref .nat-tbl th.nat-plus-hdr) {
    color: #6ee7b7 !important;
  }

  :global(#view-ref .nat-tbl td.nat-mcell) {
    background: var(--card) !important;
    border-left: 1px solid var(--border) !important;
    border-bottom: 1px solid var(--border) !important;
    padding: 10px 8px !important;
    box-shadow: none !important;
  }

  :global(#view-ref .nat-tbl td.nat-mcell.nat-pop) {
    background: color-mix(in oklch, var(--success-border) 6%, var(--card)) !important;
    box-shadow: inset 2px 0 0 color-mix(in oklch, var(--success-border) 65%, transparent) !important;
  }

  :global(#view-ref .nat-tbl td.nat-mcell.nat-neutral) {
    background: color-mix(in oklch, var(--background) 65%, var(--card)) !important;
  }

  :global(#view-ref .nat-tbl td.nat-mcell:hover) {
    background: var(--surface-elevated) !important;
  }

  :global(#view-ref .nat-tbl td.nat-mcell.active) {
    background: var(--surface-elevated) !important;
    box-shadow: inset 0 0 0 2px var(--primary) !important;
  }

  :global(#view-ref .nat-mname) {
    color: var(--foreground) !important;
    font-size: 12.5px !important;
    font-weight: 700 !important;
  }

  :global(#view-ref .nat-tbl td.nat-mcell.nat-neutral .nat-mname) {
    color: var(--muted-foreground) !important;
  }

  /* =========================================================================
     9. TRAINER'S SCHOOL (OBSIDIAN V2 HAIRLINE PLATES + UNIFIED NATURE BRIDGE)
     ========================================================================= */
  :global(#view-ref .ts-card) {
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    background: var(--card) !important;
    overflow: hidden !important;
    margin-bottom: 16px !important;
    box-shadow: none !important;
  }

  :global(#view-ref .ts-hdr) {
    position: static !important;
    background: color-mix(in oklch, var(--surface-elevated) 70%, var(--card)) !important;
    background-image: none !important;
    color: var(--foreground) !important;
    border-bottom: 1px solid var(--border) !important;
    padding: 12px 16px !important;
    font-family: var(--font-display) !important;
    font-size: 15.5px !important;
    font-weight: 750 !important;
    letter-spacing: -0.015em !important;
    box-shadow: none !important;
  }

  :global(#view-ref .ts-p),
  :global(#view-ref .ts-ul) {
    color: var(--body-ink) !important;
  }

  :global(#view-ref .ts-2col),
  :global(#view-ref .ts-3col) {
    gap: 0 !important;
    background: var(--card) !important;
    padding: 0 !important;
    margin-right: -1px !important;
    margin-bottom: -1px !important;
    border-top: 1px solid var(--border);
  }

  :global(#view-ref .ts-card > .ts-2col:first-of-type),
  :global(#view-ref .ts-card > .ts-3col:first-of-type) {
    border-top: 0;
  }

  :global(#view-ref .ts-2col > *),
  :global(#view-ref .ts-3col > *),
  :global(#view-ref .ts-subcard) {
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    padding: 16px 18px !important;
    min-width: 0;
    box-shadow:
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
  }

  :global(#view-ref .ts-sub) {
    color: var(--foreground) !important;
    border-bottom: 1px solid var(--border) !important;
    font-family: var(--font-mono) !important;
    font-size: 11px !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    padding-bottom: 6px !important;
  }

  :global(#view-ref .ts-pill-box) {
    border-radius: 6px !important;
    border: 1px solid var(--border) !important;
    background: var(--surface-elevated) !important;
    color: var(--body-ink) !important;
    box-shadow: none !important;
  }

  :global(#view-ref .ts-callout),
  :global(#view-ref .ts-tip-note) {
    border: 1px solid var(--border) !important;
    border-left: 2px solid var(--primary) !important;
    border-radius: 6px !important;
    background: var(--surface-elevated) !important;
    color: var(--body-ink) !important;
    box-shadow: none !important;
  }

  :global(#view-ref .ts-callout b),
  :global(#view-ref .ts-tip-note b) {
    color: var(--foreground) !important;
  }

  :global(#view-ref .stage-grid) {
    gap: 1px !important;
    background: var(--border) !important;
    border: 1px solid var(--border) !important;
    border-radius: 6px !important;
    overflow: hidden !important;
    margin-top: 10px !important;
  }

  :global(#view-ref .stage-cell) {
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--background) !important;
    padding: 8px 4px !important;
    gap: 2px !important;
  }

  :global(#view-ref .stage-cell span) {
    font-family: var(--font-mono) !important;
    font-size: 9.5px !important;
    font-weight: 700 !important;
  }

  :global(#view-ref .stage-cell b) {
    font-family: var(--font-mono) !important;
    font-size: 11.5px !important;
    font-weight: 700 !important;
  }

  :global(#view-ref .stage-cell.stage-neg) {
    background: color-mix(in oklch, var(--destructive) 8%, var(--background)) !important;
  }

  :global(#view-ref .stage-cell.stage-pos) {
    background: color-mix(in oklch, var(--success-border) 8%, var(--background)) !important;
  }

  :global(#view-ref .stage-cell.stage-pos span),
  :global(#view-ref .stage-cell.stage-pos b) {
    color: var(--success-fg) !important;
  }

  :global(#view-ref .stage-cell.stage-max) {
    background: color-mix(in oklch, var(--success-border) 14%, var(--background)) !important;
  }

  :global(#view-ref .ts-card > h5.ts-sub) {
    margin: 0 !important;
    padding: 12px 16px 10px !important;
    border-bottom: 1px solid var(--border) !important;
    background: var(--card) !important;
    color: var(--muted-foreground) !important;
    font-size: 10px !important;
    letter-spacing: 0.1em !important;
  }

  :global(#view-ref .st-grid) {
    padding: 0 !important;
    margin: 0 -1px 0 0 !important;
    gap: 0 !important;
    background: var(--card) !important;
    border: 0 !important;
    border-radius: 0 !important;
    overflow: visible !important;
  }

  :global(#view-ref .st-card) {
    border: 0 !important;
    border-right: 1px solid var(--border) !important;
    border-bottom: 1px solid var(--border) !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    box-shadow: none !important;
  }

  :global(#view-ref .st-card-hdr) {
    padding: 11px 16px !important;
    background: color-mix(in oklch, var(--surface-elevated) 55%, var(--card)) !important;
    border-bottom: 1px solid var(--border) !important;
  }

  :global(#view-ref .st-hud-pill) {
    min-width: 38px !important;
    height: 20px !important;
    padding: 0 7px !important;
    border-radius: 4px !important;
    background: var(--st-bg) !important;
    border: 1px solid color-mix(in oklch, var(--st-hi) 65%, var(--border)) !important;
    font-family: var(--font-mono) !important;
    font-size: 9.5px !important;
    font-weight: 800 !important;
    letter-spacing: 0.08em !important;
    line-height: 1 !important;
    color: #ffffff !important;
  }

  :global(#view-ref .st-hud-pill .st-ico-img) {
    display: none !important;
  }

  :global(#view-ref .st-brn .st-hud-pill::after) {
    content: 'BRN';
  }

  :global(#view-ref .st-par .st-hud-pill::after) {
    content: 'PAR';
  }

  :global(#view-ref .st-psn .st-hud-pill::after) {
    content: 'PSN';
  }

  :global(#view-ref .st-tox .st-hud-pill::after) {
    content: 'TOX';
  }

  :global(#view-ref .st-slp .st-hud-pill::after) {
    content: 'SLP';
  }

  :global(#view-ref .st-frz .st-hud-pill::after) {
    content: 'FRZ';
  }

  :global(#view-ref .st-card-body) {
    padding: 12px 16px !important;
    gap: 6px !important;
  }

  :global(#view-ref .st-imm) {
    padding: 8px 16px !important;
    background: var(--background) !important;
    border-top: 1px solid var(--border) !important;
  }

  :global(#view-ref .ts-stage-split) {
    padding: 0 !important;
    margin: -1px -1px -1px 0 !important;
    gap: 0 !important;
    border-top: 1px solid var(--border) !important;
    background: var(--card) !important;
  }

  :global(#view-ref .ts-stage-split > div) {
    padding: 16px 18px !important;
    margin: 0 !important;
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    box-shadow:
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
  }

  :global(#view-ref .ts-stage-split > .ts-callout) {
    background: color-mix(in oklch, var(--surface-elevated) 45%, var(--card)) !important;
    box-shadow:
      inset 2px 0 0 var(--primary),
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
  }

  :global(#view-ref .ts-nat-bridge) {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px 16px;
    margin: 0 16px 16px;
    padding: 14px 16px;
    border-radius: 6px;
    border: 1px solid var(--border);
    border-left: 2px solid var(--primary);
    background: var(--background);
  }

  :global(#view-ref .ts-nat-bridge-copy) {
    min-width: 0;
    flex: 1 1 260px;
  }

  :global(#view-ref .ts-nat-bridge-kicker) {
    font-family: var(--font-mono);
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--milestone-fg);
    margin-bottom: 2px;
  }

  :global(#view-ref .ts-nat-bridge-ttl) {
    font-size: 13.5px;
    font-weight: 700;
    color: var(--foreground);
  }

  :global(#view-ref .ts-nat-bridge-desc) {
    margin: 2px 0 0;
    font-size: 12px;
    color: var(--muted-foreground);
    line-height: 1.45;
  }

  :global(#view-ref .ts-nat-jump-btn) {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    height: 32px;
    padding: 0 12px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--surface-elevated);
    color: var(--foreground);
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
    cursor: pointer;
    transition:
      border-color 140ms ease,
      background-color 140ms ease;
  }

  :global(#view-ref .ts-nat-jump-btn:hover) {
    border-color: var(--primary);
    background: var(--secondary);
  }

  /* =========================================================================
     10. CONTROLS, QUICK MENUS, BAG & IN-GAME OPTIONS (UNIFIED 2x2 HAIRLINE PLATE)
     ========================================================================= */
  :global(#view-ref .ctl-grid) {
    display: grid !important;
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 1px !important;
    background: var(--border) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    overflow: hidden !important;
    margin-bottom: 18px !important;
  }

  @media (max-width: 720px) {
    :global(#view-ref .ctl-grid) {
      grid-template-columns: minmax(0, 1fr) !important;
    }
  }

  :global(#view-ref .ctl-card) {
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    padding: 0 !important;
    gap: 0 !important;
    box-shadow: none !important;
  }

  :global(#view-ref .ctl-card-hdr) {
    position: static !important;
    margin: 0 !important;
    padding: 11px 16px !important;
    border-top: 0 !important;
    border-left: 2px solid var(--ctl-c, var(--primary)) !important;
    border-bottom: 1px solid var(--border) !important;
    background: color-mix(in oklch, var(--surface-elevated) 60%, var(--card)) !important;
    box-shadow: none !important;
  }

  :global(#view-ref .ctl-card-ttl) {
    color: var(--foreground) !important;
    font-size: 13.5px !important;
    font-weight: 700 !important;
  }

  :global(#view-ref .ctl-kbd) {
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    font-weight: 700 !important;
    padding: 2px 7px !important;
  }

  :global(#view-ref .ctl-list) {
    padding: 12px 16px 14px 30px !important;
    gap: 6px !important;
    color: var(--body-ink) !important;
    font-size: 12.5px !important;
  }

  :global(#view-ref .ctl-list b) {
    color: var(--foreground) !important;
  }

  :global(#view-ref .opt-panel) {
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    background: var(--card) !important;
    overflow: hidden !important;
    box-shadow: none !important;
  }

  :global(#view-ref .opt-panel-hdr) {
    position: static !important;
    padding: 12px 16px !important;
    background: color-mix(in oklch, var(--surface-elevated) 65%, var(--card)) !important;
    border-bottom: 1px solid var(--border) !important;
    color: var(--foreground) !important;
    box-shadow: none !important;
  }

  :global(#view-ref .opt-panel-hdr h3) {
    color: var(--foreground) !important;
    font-size: 14px !important;
    font-weight: 750 !important;
  }

  :global(#view-ref .opt-panel-hdr span) {
    font-family: var(--font-mono) !important;
    font-size: 10.5px !important;
    color: var(--muted-foreground) !important;
  }

  :global(#view-ref .opt-cols) {
    gap: 1px !important;
    background: var(--border) !important;
  }

  :global(#view-ref .opt-col) {
    background: var(--card) !important;
    padding: 14px 16px !important;
  }

  :global(#view-ref .opt-col-ttl) {
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    letter-spacing: 0.1em !important;
    color: var(--muted-foreground) !important;
    border-bottom: 1px solid var(--border) !important;
  }

  :global(#view-ref .opt-row) {
    border-bottom: 1px solid var(--border) !important;
  }

  :global(#view-ref .opt-name) {
    color: var(--foreground) !important;
  }

  :global(#view-ref .opt-desc) {
    color: var(--muted-foreground) !important;
  }

  :global(#view-ref .opt-badge) {
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 9px !important;
    font-weight: 700 !important;
    padding: 1.5px 6px !important;
  }

  :global(#view-ref .opt-badge.opt-badge-on) {
    color: var(--success-fg) !important;
    border-color: color-mix(in oklch, var(--success-border) 45%, var(--border)) !important;
  }

  :global(#view-ref .opt-badge.opt-badge-hot) {
    color: var(--warning-fg) !important;
    border-color: color-mix(in oklch, var(--warning-border) 45%, var(--border)) !important;
  }

  /* =========================================================================
     12. COMPLETE MOVES & TMs HAIRLINE TABLES
     ========================================================================= */
  :global(#view-ref .tbl-scroll) {
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--card);
    overflow-x: auto;
  }

  :global(#view-ref .data-tbl) {
    border-collapse: collapse !important;
    border: 0 !important;
    border-radius: 0 !important;
    width: 100%;
    background: transparent !important;
  }

  :global(#view-ref .data-tbl thead th) {
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    background: var(--surface-elevated);
    border-bottom: 1px solid var(--border);
  }

  :global(#view-ref .data-tbl tbody tr:nth-child(even)) {
    background: color-mix(in oklch, var(--background) 35%, transparent) !important;
  }

  :global(#view-ref .data-tbl tbody tr.clk-row:hover) {
    background: var(--surface-elevated) !important;
  }

  :global(#view-ref .data-tbl tbody td) {
    border-bottom: 1px solid var(--border);
    font-variant-numeric: tabular-nums;
  }

  /* =========================================================================
     13. INTERACTIVE 18x18 TYPE EFFECTIVENESS CHART (FULL-WIDTH OBSIDIAN V2 PLATE)
     ========================================================================= */
  :global(#view-ref .tc-plate) {
    width: 100%;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--card);
    overflow: hidden;
  }

  :global(#view-ref .tc-bar) {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px 16px;
    padding: 10px 14px;
    border-bottom: 1px solid var(--border);
    background: color-mix(in oklch, var(--surface-elevated) 65%, var(--card));
  }

  :global(#view-ref .tc-legend) {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 12px;
  }

  :global(#view-ref .tc-leg-item) {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 11.5px;
    font-weight: 600;
    color: var(--muted-foreground);
  }

  :global(#view-ref .tc-leg-sw) {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 24px;
    height: 20px;
    padding: 0 5px;
    border-radius: 4px;
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 800;
  }

  :global(#view-ref .tc-leg-sw.is-2x) {
    background: color-mix(in oklch, #10b981 18%, var(--background));
    border: 1px solid color-mix(in oklch, #10b981 45%, var(--border));
    color: var(--success-fg);
  }

  :global(#view-ref .tc-leg-sw.is-half) {
    background: color-mix(in oklch, #ef4444 16%, var(--background));
    border: 1px solid color-mix(in oklch, #ef4444 45%, var(--border));
    color: #b91c1c;
  }

  :global(html[data-theme='dark'] #view-ref .tc-leg-sw.is-half) {
    color: #fca5a5;
  }

  :global(#view-ref .tc-leg-sw.is-0x) {
    background: var(--surface-elevated);
    border: 1px solid var(--border);
    color: var(--foreground);
  }

  :global(#view-ref .tc-bar-status) {
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }

  :global(#view-ref .tc-plate .tc-wrap) {
    width: 100% !important;
    margin: 0 !important;
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    overflow-x: auto;
  }

  :global(#view-ref .tc-plate .tc-tbl) {
    width: 100% !important;
    min-width: 684px;
    table-layout: fixed;
  }

  :global(#view-ref .tc-plate .tc-tbl th),
  :global(#view-ref .tc-plate .tc-tbl td) {
    height: 32px !important;
    border-right: 1px solid var(--border) !important;
    border-bottom: 1px solid var(--border) !important;
  }

  :global(#view-ref .tc-plate th.tc-corner) {
    background: var(--surface-elevated) !important;
    color: var(--muted-foreground) !important;
    padding: 3px 4px !important;
    width: 48px !important;
    min-width: 48px !important;
  }

  :global(#view-ref .tc-axis-line) {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 2px;
    font-family: var(--font-mono);
    font-size: 8px;
    font-weight: 800;
    line-height: 1.15;
    letter-spacing: 0.04em;
  }

  :global(#view-ref .tc-plate .tc-summary) {
    border-top: 1px solid var(--border);
    background: color-mix(in oklch, var(--background) 55%, var(--card));
    padding: 12px 14px;
  }

  :global(#view-ref .tc-sum-empty) {
    font-size: 12px;
    color: var(--muted-foreground);
  }

  :global(#view-ref .tc-sum-head) {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 10px;
  }

  :global(#view-ref .tc-sum-role) {
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }

  :global(#view-ref .tc-sum-groups) {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1px;
    background: var(--border);
    border: 1px solid var(--border);
    border-radius: 6px;
    overflow: hidden;
  }

  @media (max-width: 680px) {
    :global(#view-ref .tc-sum-groups) {
      grid-template-columns: minmax(0, 1fr);
    }
  }

  :global(#view-ref .tc-sum-cell) {
    background: var(--card);
    padding: 10px 12px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  :global(#view-ref .tc-sum-lbl) {
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }

  :global(#view-ref .tc-sum-lbl.is-good) {
    color: var(--success-fg);
  }

  :global(#view-ref .tc-sum-lbl.is-bad) {
    color: #b91c1c;
  }

  :global(html[data-theme='dark'] #view-ref .tc-sum-lbl.is-bad) {
    color: #fca5a5;
  }

  :global(#view-ref .tc-sum-chips) {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }

  :global(#view-ref .tc-sum-none) {
    font-size: 11.5px;
    color: var(--muted-foreground);
  }

  /* =========================================================================
     SHARED PIXEL RENDERING & DUPLICATE LEGENDARY MODE BADGES
     ========================================================================= */
  :global(#view-ref .sec-card) {
    border: 1px solid var(--border) !important;
    background: var(--card) !important;
    border-radius: 8px !important;
    box-shadow: none !important;
  }

  :global(#view-ref .dex-card) {
    content-visibility: visible !important;
    contain: none !important;
    contain-intrinsic-block-size: auto !important;
  }

  :global(#view-ref .leg-dex-card img:not(.v2-leg-art)),
  :global(#view-ref .trc-card img),
  :global(#view-ref .grotto-card img),
  :global(#view-ref .ki-card img),
  :global(#view-ref .sec-card img) {
    image-rendering: pixelated;
  }

  :global(.leg-mode-badge) {
    display: inline-flex;
    align-items: center;
    padding: 1px 6px;
    margin-left: 4px;
    border-radius: 4px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 800;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    vertical-align: middle;
  }
  :global(.leg-mode-badge.is-normal) {
    background: rgba(59, 130, 246, 0.14);
    border: 1px solid rgba(96, 165, 250, 0.45);
    color: #1d4ed8;
  }
  :global(.leg-mode-badge.is-respawn) {
    background: rgba(168, 85, 247, 0.15);
    border: 1px solid rgba(168, 85, 247, 0.45);
    color: #6b21a8;
  }
  :global(.leg-mode-badge.is-challenge) {
    background: rgba(239, 68, 68, 0.15);
    border: 1px solid rgba(248, 113, 113, 0.5);
    color: #9f1239;
  }
  :global(html[data-theme='dark'] .leg-mode-badge.is-normal) {
    color: #bfdbfe;
  }
  :global(html[data-theme='dark'] .leg-mode-badge.is-respawn) {
    color: #e9d5ff;
  }
  :global(html[data-theme='dark'] .leg-mode-badge.is-challenge) {
    color: #fecaca;
  }
</style>
