import { esc } from '../assets';
import { ITEMS_DB, MOVES } from '../data';
import { isElement } from '../dom-guards';
import {
  DEX_EDITORIAL_ART,
  RIVAL_STARTER_MATCHUPS,
  TRAINER_PORTRAIT_ART,
  getEditorialArtUrl,
  getTrainerArtWrapPolygon,
  getTrainerArtUrl,
  resolveTrainerArtSlug,
} from '../editorial-art';
import type { EditorialArtEntry } from '../editorial-art';
import type { DossierMonInput, TeamScoutingSummary } from '../trainer-dossier';
import type { Difficulty, TrainerRec } from '../types';
import {
  activateEditorialPlaybookTab,
  normalizeTypeSlug,
  refreshBossSpreadV2,
  setPlaybookPlanExpanded,
  toggleEditorialPlaybookPlan,
  upgradeBossSpreadV2,
} from './editorial-bosses';
import { jumpToChapterBossAnchor, syncChapterTransitRailsV2, upgradeChapterPlateV2 } from './editorial-chapters';
import {
  refreshMiniBossPlatesV2,
  syncChecklistProgressV2,
  syncMiniBossStarterV2,
  upgradeWalkthroughExtrasV2,
} from './editorial-extras';
import { upgradeLegendarySpreadsV2 } from './editorial-legendaries';
import { syncRivalStarterV2, upgradeRivalSpreadV2 } from './editorial-rivals';
import { syncRouteFolioProgressV2, upgradeRouteFolioV2 } from './editorial-routes';
import { countTrackerCompletion } from './tracker';
import { scoutBossTeamSync } from './services';
import type { BossScoutingReport } from './services';

export type GuideDomScope = Document | DocumentFragment | Element;

function collectMatching<T extends Element>(root: GuideDomScope, selector: string): Array<T> {
  const out: Array<T> = [];
  if (isElement(root) && root.matches(selector)) {
    out.push(root as T);
  }
  root.querySelectorAll<T>(selector).forEach((el) => {
    out.push(el);
  });
  return out;
}

export interface EditorialScoutingContext {
  readonly dataReady: boolean;
  readonly activeDiff: Difficulty;
  readonly getTrainer: (tidStr: string) => TrainerRec | undefined;
  readonly getTrainerParty: (tr: TrainerRec, diff: Difficulty) => ReadonlyArray<DossierMonInput>;
  readonly types: ReadonlyArray<string>;
  readonly typeEff: ReadonlyArray<ReadonlyArray<number>>;
  readonly renderTypePillSm: (ti: number) => string;
  readonly scoutingCache?: Map<string, BossScoutingReport> | undefined;
}

export function resolveDexEditorialArt(p: { readonly d?: number; readonly s?: string }): EditorialArtEntry | undefined {
  if (p.s === '646_f2') {
    return DEX_EDITORIAL_ART[10_022];
  }
  if (p.s === '646_f1') {
    return DEX_EDITORIAL_ART[10_023];
  }
  return typeof p.d === 'number' ? DEX_EDITORIAL_ART[p.d] : undefined;
}

export function buildDexEditorialArtToggleHtml(art: EditorialArtEntry | undefined): string {
  if (!art) {
    return '';
  }
  return (
    `<button type="button" class="dex-art-swap-btn shrink-0" data-ed-art-toggle="1" ` +
    `data-ed-art-src="${esc(getEditorialArtUrl(art.slug))}" data-ed-art-alt="${esc(art.alt)}" data-ed-art-name="${esc(art.name)}" ` +
    `aria-pressed="false" title="Swap between pixel sprite and official Ken Sugimori artwork"><span>Artwork</span></button>`
  );
}

// Retained for backwards compatibility with callers/tests; Pokédex modal uses in-place pedestal swap (0px shift).
export function buildDexEditorialArtPanelHtml(art: EditorialArtEntry | undefined): string {
  if (!art) {
    return '';
  }
  return (
    '<div class="dex-ed-art-panel [grid-column:1_/_-1] items-center gap-3 pt-2 mt-1 [border-top:1px_solid_var(--border)]" data-ed-art-panel="1" hidden>' +
    `<img class="w-24 h-24 object-contain shrink-0 rounded-[10px] [filter:drop-shadow(0_6px_14px_rgba(9,9,11,.18))]" src="${getEditorialArtUrl(art.slug)}" alt="${esc(art.alt)}" width="96" height="96" loading="lazy" decoding="async">` +
    '<div class="min-w-0 flex flex-col gap-0.5">' +
    '<span class="text-[10px] font-black uppercase tracking-[.07em] text-muted-foreground">Official Illustration</span>' +
    `<strong class="text-[13px] font-extrabold text-foreground">${esc(art.name)}</strong>` +
    '<span class="text-[11px] text-muted-foreground">Ken Sugimori archival artwork</span>' +
    '</div></div>'
  );
}

function getCachedScoutingReport(
  cacheKey: string,
  mons: ReadonlyArray<DossierMonInput>,
  ctx: EditorialScoutingContext,
): BossScoutingReport {
  const cached = ctx.scoutingCache?.get(cacheKey);
  if (cached) {
    return cached;
  }
  const report = scoutBossTeamSync(cacheKey, mons, ctx.types, ctx.typeEff);
  ctx.scoutingCache?.set(cacheKey, report);
  return report;
}

interface SpeedLadderRow {
  readonly name: string;
  readonly speed: number;
  readonly lv: number;
  readonly isAce: boolean;
  readonly isLead: boolean;
  readonly trMonKey: string;
}

function computeSpeedLadder(mons: ReadonlyArray<DossierMonInput>): Array<SpeedLadderRow> {
  const rows: Array<SpeedLadderRow> = [];
  const lastIdx = mons.length - 1;
  for (let i = 0; i < mons.length; i++) {
    const m = mons[i];
    if (!m) {
      continue;
    }
    const spe = Number(m.tm.st?.[5] ?? 0);
    if (!Number.isFinite(spe) || spe <= 0) {
      continue;
    }
    rows.push({
      name: m.p?.n || `Slot ${i + 1}`,
      speed: spe,
      lv: Number(m.tm.lv ?? 0),
      isAce: i === lastIdx && mons.length > 1,
      isLead: i === 0,
      trMonKey: m.k,
    });
  }
  rows.sort((a, b) => b.speed - a.speed || b.lv - a.lv);
  return rows;
}

function buildWeaknessHeatBarHtml(report: BossScoutingReport, ctx: EditorialScoutingContext): string {
  const teamCount = Math.max(1, report.scouting.count);
  const items = report.scouting.weaknesses.filter((w) => w.count >= 2).slice(0, 6);
  if (items.length === 0) {
    return '<div class="ed-heat-empty text-xs text-muted-foreground">No shared type weaknesses across 2+ team members.</div>';
  }
  return (
    '<div class="ed-heat-bars flex flex-col gap-1.5">' +
    items
      .map((w) => {
        const tName = ctx.types[w.ti] || '';
        const pct = Math.min(100, Math.round((w.count / teamCount) * 100));
        const severity = w.count >= Math.ceil(teamCount * 0.6) ? ' is-hot' : '';
        return (
          `<div class="ed-heat-row flex items-center gap-2" title="${esc(`${tName} hits ${w.count}/${teamCount} Pokémon super-effectively`)}">` +
          `<span class="ed-heat-type inline-flex items-center gap-1 min-w-[68px]">${ctx.renderTypePillSm(w.ti)}<span class="text-[11px] font-bold">${esc(tName)}</span></span>` +
          `<div class="ed-heat-track flex-1 h-2 rounded-full bg-slate-200/80 overflow-hidden"><div class="ed-heat-fill h-full rounded-full${severity}" style="width:${pct}%"></div></div>` +
          `<span class="ed-heat-cnt text-[11px] font-black tabular-nums min-w-[34px] text-right">${w.count}/${teamCount}</span>` +
          '</div>'
        );
      })
      .join('') +
    '</div>'
  );
}

export function buildBossScoutingPanelHtml(
  tidStr: string,
  paneMode: 'normal' | 'challenge',
  ctx: EditorialScoutingContext,
): string {
  if (!ctx.dataReady || !tidStr) {
    return '<div class="ed-scout-panel-loading text-xs text-muted-foreground">Loading speed tiers &amp; weakness breakdown…</div>';
  }
  const tr = ctx.getTrainer(tidStr);
  if (!tr) {
    return '';
  }
  const effDiff: Difficulty = paneMode === 'challenge' ? 'challenge' : ctx.activeDiff === 'easy' ? 'easy' : 'normal';
  const cacheKey = `${tidStr}:${effDiff}`;
  const mons = ctx.getTrainerParty(tr, effDiff);
  const report = getCachedScoutingReport(cacheKey, mons, ctx);
  const ladder = computeSpeedLadder(mons);
  const maxSpe = Math.max(1, ladder[0]?.speed ?? report.scouting.maxSpe ?? 1);

  const ladderHtml =
    ladder.length > 0
      ? '<div class="ed-speed-ladder flex flex-col gap-1.5">' +
        ladder
          .map((row) => {
            const pct = Math.max(18, Math.min(100, Math.round((row.speed / maxSpe) * 100)));
            const badge = row.isAce
              ? '<span class="ed-spe-badge is-ace">ACE</span>'
              : row.isLead
                ? '<span class="ed-spe-badge is-lead">LEAD</span>'
                : '';
            return (
              `<div class="ed-spe-row flex items-center gap-2">` +
              `<span class="ed-spe-name text-xs font-bold min-w-[104px] truncate">${esc(row.name)} ${badge}</span>` +
              `<div class="ed-spe-track flex-1 h-2 rounded-full bg-slate-200/80 overflow-hidden"><div class="ed-spe-fill h-full rounded-full" style="width:${pct}%"></div></div>` +
              `<span class="ed-spe-val text-xs font-black tabular-nums min-w-[46px] text-right">${row.speed} Spe</span>` +
              '</div>'
            );
          })
          .join('') +
        '</div>'
      : '<div class="text-xs text-muted-foreground">Speed data unavailable.</div>';

  return (
    '<div class="ed-scout-panel-grid grid grid-cols-1 gap-3">' +
    `<div class="ed-scout-card"><div class="ed-scout-card-hdr text-[11px] font-black uppercase tracking-wider mb-2">Speed Tier Ladder (${esc(effDiff)})</div>${ladderHtml}</div>` +
    `<div class="ed-scout-card"><div class="ed-scout-card-hdr text-[11px] font-black uppercase tracking-wider mb-2">Weakness Heat Bar</div>${buildWeaknessHeatBarHtml(report, ctx)}</div>` +
    '</div>'
  );
}

export function buildBossScoutingInnerHtml(
  tidStr: string,
  paneMode: 'normal' | 'challenge',
  ctx: EditorialScoutingContext,
): string {
  let weakHtml = '<span class="ed-scout-val text-muted-foreground">Scouting…</span>';
  let speedHtml = '<span class="ed-scout-cap">--</span>';
  const activeDiff = ctx.activeDiff;

  if (ctx.dataReady) {
    const tr = ctx.getTrainer(tidStr);
    if (tr) {
      const effDiff: Difficulty = paneMode === 'challenge' ? 'challenge' : activeDiff === 'easy' ? 'easy' : 'normal';
      const cacheKey = `${tidStr}:${effDiff}`;
      const mons = ctx.getTrainerParty(tr, effDiff);
      const report = getCachedScoutingReport(cacheKey, mons, ctx);
      const scouting: TeamScoutingSummary = report.scouting;
      const teamCount = Math.max(1, scouting.count);
      if (report.sharedWeaknesses.length > 0) {
        weakHtml = report.sharedWeaknesses
          .map((w) => {
            const tName = ctx.types[w.ti] || '';
            const heatPct = Math.min(100, Math.round((w.count / teamCount) * 100));
            const tip = `${tName} hits ${w.count}/${scouting.count} team members super-effectively`;
            return (
              `<span class="ed-scout-weak-chip inline-flex items-center gap-1" title="${esc(tip)}">` +
              `${ctx.renderTypePillSm(w.ti)}<b class="text-[10.5px] font-black tabular-nums">×${w.count}</b>` +
              `<span class="ed-scout-heat-mini" aria-hidden="true"><i style="width:${heatPct}%"></i></span>` +
              '</span>'
            );
          })
          .join('');
      } else {
        weakHtml = '<span class="ed-scout-val text-muted-foreground">Balanced</span>';
      }
      const ladder = computeSpeedLadder(mons);
      const topSpe = ladder[0]?.speed ?? scouting.maxSpe;
      const topName = ladder[0]?.name ?? scouting.fastestName;
      const aceEntry = ladder.find((r) => r.isAce);
      const aceSpe = aceEntry?.speed ?? report.aceSpe;
      const aceName = aceEntry?.name ?? report.aceName;
      if (topSpe > 0) {
        const speLabel = aceSpe > 0 && aceSpe !== topSpe ? `Top ${topSpe} · Ace ${aceSpe}` : `${topSpe}`;
        const speTip =
          aceSpe > 0 && aceSpe !== topSpe
            ? `Fastest: ${topName} (${topSpe} Spe) · Ace: ${aceName} (${aceSpe} Spe)`
            : `Fastest: ${topName} (${topSpe} Spe)`;
        speedHtml = `<span class="ed-scout-cap" title="${esc(speTip)}">${esc(speLabel)}</span>`;
      }
    }
  }

  const diffBtns =
    '<div class="trm-diff-seg inline-flex items-stretch h-7 p-0.5 gap-0.5 rounded-[6px] bg-[var(--background)] border border-border" role="radiogroup" aria-label="Boss difficulty">' +
    `<button type="button" class="trm-diff-btn is-easy${activeDiff === 'easy' ? ' active' : ''}" data-ed-diff="easy" role="radio" aria-checked="${activeDiff === 'easy'}">Easy</button>` +
    `<button type="button" class="trm-diff-btn is-normal${activeDiff === 'normal' ? ' active' : ''}" data-ed-diff="normal" role="radio" aria-checked="${activeDiff === 'normal'}">Normal</button>` +
    `<button type="button" class="trm-diff-btn is-challenge${activeDiff === 'challenge' ? ' active' : ''}" data-ed-diff="challenge" role="radio" aria-checked="${activeDiff === 'challenge'}">Challenge</button>` +
    '</div>';
  const dossierBtn = `<button type="button" class="gm-walk-btn is-sm is-sec" data-trainer-link="${esc(tidStr)}" title="Open full trainer scouting dossier"><span>Dossier</span></button>`;

  return (
    `<div class="ed-scout-group"><span class="ed-scout-lbl">Shared Weak</span><span class="ed-scout-val inline-flex items-center gap-1.5 flex-wrap">${weakHtml}</span></div>` +
    `<div class="ed-scout-group"><span class="ed-scout-lbl">Top Spe</span>${speedHtml}</div>` +
    `<div class="ed-scout-diff">${diffBtns}${dossierBtn}</div>`
  );
}

export function refreshBossScoutingBars(root: GuideDomScope, ctx: EditorialScoutingContext): void {
  collectMatching<HTMLElement>(root, '.boss-spread[data-ed-v2-boss="1"]').forEach((spread) => {
    refreshBossSpreadV2(spread, ctx);
  });
  refreshMiniBossPlatesV2(root, ctx);
  // Refresh item links on rewards once ITEMS_DB has loaded
  linkifyRewardItemsInDom(root);
  if (!ctx.dataReady) {
    return;
  }
  collectMatching<HTMLElement>(root, '.ed-scouting-bar[data-ed-scout-tid]').forEach((bar) => {
    const tidStr = bar.dataset['edScoutTid'] || '';
    if (!tidStr) {
      return;
    }
    const paneMode: 'normal' | 'challenge' = bar.dataset['edScoutPane'] === 'challenge' ? 'challenge' : 'normal';
    bar.innerHTML = buildBossScoutingInnerHtml(tidStr, paneMode, ctx);
    delete bar.dataset['edScoutPending'];
  });
  root.querySelectorAll<HTMLElement>('.ed-boss-scouting-panel[data-ed-scout-tid]').forEach((panel) => {
    const tidStr =
      ctx.activeDiff === 'challenge' && panel.dataset['edScoutChalTid']
        ? panel.dataset['edScoutChalTid']
        : panel.dataset['edScoutTid'] || '';
    if (!tidStr) {
      return;
    }
    const paneMode: 'normal' | 'challenge' = ctx.activeDiff === 'challenge' ? 'challenge' : 'normal';
    panel.innerHTML = buildBossScoutingPanelHtml(tidStr, paneMode, ctx);
    delete panel.dataset['edScoutPending'];
  });
}

export interface TrainerArtHost {
  readonly dataset: Record<string, string | undefined>;
  insertAdjacentHTML(position: InsertPosition, text: string): void;
}

export function injectTrainerPortraitArt(host: TrainerArtHost, bossSlugOrName: string): string | null {
  if (host.dataset['edTrainerArt']) {
    return host.dataset['edTrainerArt'] ?? null;
  }
  const slug = resolveTrainerArtSlug(bossSlugOrName);
  if (!slug) {
    return null;
  }
  const entry = TRAINER_PORTRAIT_ART[slug];
  const width = entry?.width ?? 180;
  const height = entry?.height ?? 360;
  const wrapPolygon = getTrainerArtWrapPolygon(slug, 'left');
  const wrapStyle = wrapPolygon ? ` style="shape-outside:${wrapPolygon}"` : '';
  host.dataset['edTrainerArt'] = slug;
  host.insertAdjacentHTML(
    'afterbegin',
    `<img class="ed-trainer-art" src="${getTrainerArtUrl(slug)}" alt="" aria-hidden="true" width="${width}" height="${height}" loading="lazy" decoding="async"${wrapStyle} onerror="this.hidden=true">`,
  );
  return slug;
}

export function handleEditorialPlaybookTabClick(target: EventTarget | null): boolean {
  if (!isElement(target)) {
    return false;
  }
  const btn = target.closest<HTMLElement>('[data-ed-pb-tab]');
  if (!btn) {
    return false;
  }
  return activateEditorialPlaybookTab(btn);
}

export function handleEditorialPlaybookPlanClick(target: EventTarget | null): boolean {
  if (!isElement(target)) {
    return false;
  }
  const btn = target.closest<HTMLElement>('[data-v2-pb-toggle]');
  if (!btn) {
    return false;
  }
  return toggleEditorialPlaybookPlan(btn);
}

export { setPlaybookPlanExpanded };

export function handleEditorialBossTabClick(target: EventTarget | null): boolean {
  if (!isElement(target)) {
    return false;
  }
  const btn = target.closest<HTMLElement>('[data-ed-boss-tab]');
  if (!btn) {
    return false;
  }
  const spread = btn.closest<HTMLElement>('.boss-spread');
  if (!spread) {
    return false;
  }
  const tabKey = btn.dataset['edBossTab'] || '';
  if (!tabKey) {
    return false;
  }
  spread.dataset['edBossActiveTab'] = tabKey;
  spread.querySelectorAll<HTMLElement>('[data-ed-boss-tab]').forEach((tabBtn) => {
    const isActive = tabBtn.dataset['edBossTab'] === tabKey;
    tabBtn.classList.toggle('active', isActive);
    tabBtn.setAttribute('aria-selected', isActive ? 'true' : 'false');
    tabBtn.dataset['active'] = isActive ? 'true' : 'false';
  });
  spread.querySelectorAll<HTMLElement>('[data-ed-boss-panel]').forEach((panel) => {
    const isActive = panel.dataset['edBossPanel'] === tabKey;
    panel.dataset['active'] = isActive ? 'true' : 'false';
    if (panel.classList.contains('ed-boss-scouting-panel')) {
      panel.hidden = !isActive;
    }
  });
  return true;
}

function upgradePlaybookAccordions(solBox: HTMLElement, spreadId: string): void {
  const plansWrap = solBox.querySelector<HTMLElement>('.sol-plans');
  if (!plansWrap || plansWrap.dataset['edPbAccordion'] === '1') {
    return;
  }
  const cards = [...plansWrap.querySelectorAll<HTMLElement>(':scope > .sol-plan-card')];
  if (cards.length < 2) {
    return;
  }
  plansWrap.dataset['edPbAccordion'] = '1';
  const doc = solBox.ownerDocument;
  const groupName = `ed-pb-${spreadId || 'boss'}`;

  cards.forEach((card, idx) => {
    if (card.tagName === 'DETAILS') {
      return;
    }
    const details = doc.createElement('details');
    details.className = `${card.className} ed-pb-plan`.trim();
    details.setAttribute('name', groupName);
    if (idx === 0) {
      details.open = true;
    }
    const head = card.querySelector<HTMLElement>(':scope > .sol-plan-head');
    const summary = doc.createElement('summary');
    summary.className = 'sol-plan-head ed-pb-summary';
    if (head) {
      while (head.firstChild) {
        summary.append(head.firstChild);
      }
      head.remove();
    } else {
      summary.textContent = `Strategy ${idx + 1}`;
    }
    const body = doc.createElement('div');
    body.className = 'ed-pb-body';
    while (card.firstChild) {
      body.append(card.firstChild);
    }
    details.append(summary, body);
    card.replaceWith(details);
  });
}

export function upgradeBossDoublePageSpread(spread: HTMLElement, ctx?: EditorialScoutingContext): boolean {
  if (spread.classList.contains('ed-dps')) {
    return false;
  }
  const mpBody = spread.querySelector<HTMLElement>(':scope > .mp-body');
  if (!mpBody) {
    return false;
  }
  const diffPanes = [...mpBody.querySelectorAll<HTMLElement>(':scope > .diff-pane')];
  const solBox = mpBody.querySelector<HTMLElement>(':scope > .sol-box');
  const dossierGrid = mpBody.querySelector<HTMLElement>(':scope > .mp-dossier-grid');
  const briefBox = mpBody.querySelector<HTMLElement>(':scope > .brief-box');
  const hasRightContent = Boolean(solBox || dossierGrid || briefBox);
  if (diffPanes.length === 0 || !hasRightContent) {
    return false;
  }

  const doc = spread.ownerDocument;
  const spreadId = spread.id || 'boss';
  if (solBox) {
    upgradePlaybookAccordions(solBox, spreadId);
  }

  const grid = doc.createElement('div');
  grid.className = 'ed-dps-grid ed-dps-spread-grid';

  const leftCol = doc.createElement('div');
  leftCol.className = 'ed-dps-left min-w-0';
  leftCol.dataset['edBossPanel'] = 'team';
  leftCol.dataset['active'] = 'true';
  for (const pane of diffPanes) {
    leftCol.append(pane);
  }

  const rightCol = doc.createElement('div');
  rightCol.className = 'ed-dps-right ed-playbook min-w-0';
  rightCol.dataset['edBossPanel'] = 'playbook';
  rightCol.dataset['active'] = 'false';

  const hasStrategy = Boolean(solBox);
  const hasDossier = Boolean(dossierGrid || briefBox);

  if (hasStrategy && hasDossier) {
    const tabs = doc.createElement('div');
    tabs.className = 'ed-playbook-tabs gm-seg-bar mb-1';
    tabs.setAttribute('role', 'tablist');
    tabs.setAttribute('aria-label', 'Boss Strategy Playbook');
    tabs.innerHTML =
      '<button type="button" class="gm-seg-btn active" role="tab" aria-selected="true" data-ed-pb-tab="strategy">Strategy Playbook</button>' +
      '<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" data-ed-pb-tab="dossier">Dossier &amp; Gym Briefing</button>';
    rightCol.append(tabs);
  }

  if (solBox) {
    const stratPane = doc.createElement('div');
    stratPane.className = 'ed-playbook-pane active';
    stratPane.dataset['edPbPane'] = 'strategy';
    stratPane.append(solBox);
    rightCol.append(stratPane);
  }

  if (hasDossier) {
    const dossierPane = doc.createElement('div');
    dossierPane.className = hasStrategy ? 'ed-playbook-pane' : 'ed-playbook-pane active';
    dossierPane.dataset['edPbPane'] = 'dossier';
    if (hasStrategy) {
      dossierPane.hidden = true;
    }
    if (dossierGrid) {
      dossierPane.append(dossierGrid);
    }
    if (briefBox) {
      dossierPane.append(briefBox);
    }
    rightCol.append(dossierPane);
  }

  // Mobile 3-tab strip: Team | Playbook | Scouting
  const mobileTabs = doc.createElement('div');
  mobileTabs.className = 'ed-boss-tabs is-mobile-only';
  mobileTabs.setAttribute('role', 'tablist');
  mobileTabs.setAttribute('aria-label', 'Boss Spread Sections');
  mobileTabs.innerHTML =
    '<button type="button" class="ed-boss-tab active" role="tab" aria-selected="true" data-active="true" data-ed-boss-tab="team">Team</button>' +
    '<button type="button" class="ed-boss-tab" role="tab" aria-selected="false" data-active="false" data-ed-boss-tab="playbook">Playbook</button>' +
    '<button type="button" class="ed-boss-tab" role="tab" aria-selected="false" data-active="false" data-ed-boss-tab="scouting">Scouting</button>';

  const pedestal = spread.querySelector<HTMLElement>('.mp-pedestal[data-trainer-link]');
  const primaryTid =
    pedestal?.dataset['trainerLink'] ||
    leftCol.querySelector<HTMLElement>('.mode-hdr[data-trainer-link]')?.dataset['trainerLink'] ||
    '';
  const chalTid = pedestal?.dataset['trChal'] || '';

  const scoutingPanel = doc.createElement('div');
  scoutingPanel.className = 'ed-boss-panel ed-boss-scouting-panel';
  scoutingPanel.dataset['edBossPanel'] = 'scouting';
  scoutingPanel.dataset['active'] = 'false';
  scoutingPanel.hidden = true;
  if (primaryTid) {
    scoutingPanel.dataset['edScoutTid'] = primaryTid;
    if (chalTid) {
      scoutingPanel.dataset['edScoutChalTid'] = chalTid;
    }
    if (ctx) {
      const effTid = ctx.activeDiff === 'challenge' && chalTid ? chalTid : primaryTid;
      const paneMode: 'normal' | 'challenge' = ctx.activeDiff === 'challenge' ? 'challenge' : 'normal';
      if (!ctx.dataReady) {
        scoutingPanel.dataset['edScoutPending'] = '1';
      }
      scoutingPanel.innerHTML = buildBossScoutingPanelHtml(effTid, paneMode, ctx);
    }
  }

  grid.append(leftCol, rightCol);
  const badgeBar = mpBody.querySelector(':scope > .badge-obtain-bar');
  if (badgeBar) {
    badgeBar.before(mobileTabs, grid, scoutingPanel);
  } else {
    mpBody.prepend(mobileTabs, grid, scoutingPanel);
  }
  spread.dataset['edBossActiveTab'] = 'team';
  spread.classList.add('ed-dps');
  return true;
}

export { syncChapterTransitRailsV2, syncChecklistProgressV2 };

export function refreshRouteHeaderProgress(root: GuideDomScope): void {
  const spreads = new Set<HTMLElement>(collectMatching<HTMLElement>(root, '.route-spread'));
  if (isElement(root)) {
    const enclosing = root.closest<HTMLElement>('.route-spread');
    if (enclosing) {
      spreads.add(enclosing);
    }
  }
  spreads.forEach((spread) => {
    if (spread.dataset['edV2Route'] === '1') {
      syncRouteFolioProgressV2(spread);
      return;
    }
    const { done, total } = countTrackerCompletion(spread);
    const badge = spread.querySelector<HTMLElement>(
      ':scope > .rs-main-sec > .rs-hdr [data-ed-route-prog], :scope > .rs-hdr [data-ed-route-prog]',
    );
    if (badge) {
      badge.textContent = `${done}/${total}`;
      badge.classList.toggle('is-complete', total > 0 && done === total);
      badge.title = `${done} of ${total} checklist items completed in this route`;
    }
    const hideBtn = spread.querySelector<HTMLElement>(
      ':scope > .rs-main-sec > .rs-hdr [data-ed-hide-done], :scope > .rs-hdr [data-ed-hide-done]',
    );
    if (hideBtn) {
      hideBtn.remove();
    }
  });
}

export function syncStarterConfrontationBanners(root: GuideDomScope, starterRaw: string | undefined): void {
  const starter = starterRaw === 'snivy' || starterRaw === 'tepig' || starterRaw === 'oshawott' ? starterRaw : null;
  collectMatching<HTMLElement>(root, '.sd-card[data-ed-v2-rival="1"]').forEach((card) => {
    syncRivalStarterV2(card, starter ?? 'none');
  });
  syncMiniBossStarterV2(root, starter ?? 'snivy');
  const matchup = starter ? RIVAL_STARTER_MATCHUPS[starter] : null;
  collectMatching<HTMLElement>(root, '.sd-card.ed-confrontation').forEach((card) => {
    const hasStarterBranch = Boolean(card.querySelector('.stvar-wrap'));
    const existing = card.querySelector<HTMLElement>('.ed-starter-vs');
    if (!hasStarterBranch || !matchup) {
      existing?.remove();
      return;
    }
    const html =
      `<span class="ed-starter-vs-side is-you"><img class="ed-starter-vs-art" src="${getEditorialArtUrl(matchup.playerSlug)}" alt="${esc(matchup.playerName)}" width="28" height="28" loading="lazy" decoding="async"><span>Your ${esc(matchup.playerName)}</span></span>` +
      '<span class="ed-starter-vs-slash" aria-hidden="true">VS</span>' +
      `<span class="ed-starter-vs-side is-rival"><img class="ed-starter-vs-art" src="${getEditorialArtUrl(matchup.rivalSlug)}" alt="${esc(matchup.rivalName)}" width="28" height="28" loading="lazy" decoding="async"><span>Rival ${esc(matchup.rivalName)}</span></span>`;
    if (existing) {
      existing.innerHTML = html;
      return;
    }
    const hdr = card.querySelector<HTMLElement>('.sd-hdr');
    if (!hdr) {
      return;
    }
    const strip = card.ownerDocument.createElement('div');
    strip.className = 'ed-starter-vs';
    strip.innerHTML = html;
    hdr.append(strip);
  });
}

export interface EditorialUpgradeResult {
  readonly hasPendingScout: boolean;
  readonly upgradedBossSpreads: number;
  readonly injectedTrainerPortraits: number;
  readonly upgradedRouteFolios: number;
}

function upgradeHeroActionPills(root: GuideDomScope): void {
  const specs: ReadonlyArray<{
    readonly selector: string;
    readonly idle: string;
    readonly done: string;
  }> = [
    { selector: '.boss-spread > .mp-topbar > label.trk-pill-lbl', idle: 'Defeated', done: 'Defeated' },
    { selector: '.sd-card > .sd-topbar > label.trk-pill-lbl', idle: 'Defeated', done: 'Defeated' },
    { selector: '.mb-card > .mb-topbar > label.trk-pill-lbl', idle: 'Defeated', done: 'Defeated' },
    { selector: '.ev-beat-card > .ev-beat-top .ev-beat-acts > label.trk-pill-lbl', idle: 'Done', done: 'Done' },
  ];

  for (const { selector, idle, done } of specs) {
    root.querySelectorAll<HTMLLabelElement>(selector).forEach((lbl) => {
      if (lbl.classList.contains('trk-action-pill')) {
        return;
      }
      const cb = lbl.querySelector<HTMLInputElement>('input.trk-cb[data-trk]');
      if (!cb) {
        return;
      }
      lbl.classList.remove('trk-cb-only', 'trk-pill-sm');
      lbl.classList.add('trk-action-pill');
      lbl.dataset['trkVerbIdle'] = idle;
      lbl.dataset['trkVerbDone'] = done;

      const isDone = cb.checked;
      lbl.classList.toggle('trk-done', isDone);
      const span = lbl.ownerDocument.createElement('span');
      span.className = 'trk-pill-txt';
      span.dataset['trkIdle'] = idle;
      span.dataset['trkDone'] = done;
      span.textContent = isDone ? done : idle;
      lbl.append(span);
      lbl.setAttribute('aria-label', isDone ? `${done}: click to unmark` : idle);
    });
  }
}

function extractChipTypeName(icon: Element): string {
  const aria = icon.getAttribute('aria-label') || icon.getAttribute('title') || '';
  if (aria.trim()) {
    return aria.trim();
  }
  for (const cls of icon.classList) {
    if (cls.startsWith('t-bg-')) {
      const slug = cls.slice(5);
      return slug ? slug.charAt(0).toUpperCase() + slug.slice(1) : 'Normal';
    }
  }
  return 'Normal';
}

const BOSS_CHIP_CHEVRON_RIGHT_SVG =
  '<svg class="size-3.5 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 3.5 4.5 4.5L6 12.5"/></svg>';
const BOSS_CHIP_CHEVRON_DOWN_SVG =
  '<svg class="size-3.5 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m3.5 6 4.5 4.5L12.5 6"/></svg>';

function resolveBossChipTargetId(chip: HTMLElement): string {
  const rawHref = (chip.getAttribute('href') || chip.dataset['v2BossJump'] || '').trim();
  if (rawHref.startsWith('#') && rawHref.length > 1) {
    return rawHref.slice(1).trim();
  }
  if (rawHref && !rawHref.includes('/')) {
    return rawHref;
  }
  const bossName = chip.querySelector('.ch-boss-meta b')?.textContent?.trim() || '';
  if (bossName) {
    const slug = bossName
      .toLowerCase()
      .replaceAll(/[^a-z0-9]+/g, '-')
      .replaceAll(/^-|-$/g, '');
    if (slug) {
      return `boss-${slug}`;
    }
  }
  return '';
}

function bindBossChipJumpClick(chip: HTMLElement, targetId: string): void {
  if (!targetId || chip.dataset['v2BossJumpBound'] === '1') {
    return;
  }
  chip.dataset['v2BossJumpBound'] = '1';
  chip.dataset['v2BossJump'] = targetId;
  if (chip.tagName === 'A') {
    chip.setAttribute('href', `#${targetId}`);
  }
  chip.addEventListener('click', (ev) => {
    if (ev.defaultPrevented || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button !== 0) {
      return;
    }
    ev.preventDefault();
    ev.stopPropagation();
    jumpToChapterBossAnchor(targetId, chip);
  });
}

function upgradeChapterBossChips(root: GuideDomScope): void {
  collectMatching<HTMLElement>(root, '.ch-banner .ch-boss-chip').forEach((chip) => {
    const targetId = resolveBossChipTargetId(chip);
    bindBossChipJumpClick(chip, targetId);

    if (chip.dataset['edV2BossChip'] === '1') {
      return;
    }
    chip.dataset['edV2BossChip'] = '1';
    chip.classList.add(
      'v2-ch-boss-chip',
      'rounded-[6px]',
      'border',
      'border-border',
      'bg-[var(--card)]',
      'px-2.5',
      'py-1.5',
      'gap-2',
      'shadow-none',
      'backdrop-blur-none',
      'transition-colors',
      'hover:bg-[var(--surface-elevated)]',
      'hover:border-primary/60',
    );

    const spr = chip.querySelector<HTMLImageElement>('img.ch-boss-spr');
    if (spr) {
      spr.classList.add('ed-pixel-sprite', 'w-8', 'h-8', 'rounded-none', 'bg-transparent', 'border-0', 'p-0');
    }

    const arr = chip.querySelector<HTMLElement>('.ch-boss-arr');
    if (arr) {
      arr.innerHTML = BOSS_CHIP_CHEVRON_RIGHT_SVG;
    } else if (chip.classList.contains('ch-boss-more')) {
      const cleanLabel = (chip.textContent || '')
        .replaceAll(/[\u2190-\u2199\u21c4\u21d0-\u21d4\u2794\u279c-\u27a4]/gu, '')
        .trim();
      chip.innerHTML = `<span>${esc(cleanLabel || 'More')}</span>${BOSS_CHIP_CHEVRON_DOWN_SVG}`;
    }

    const sub = chip.querySelector<HTMLElement>('.ch-boss-sub');
    if (sub) {
      sub.classList.add('inline-flex', 'items-center', 'gap-1.5', 'font-mono', 'text-[10px]', 'tabular-nums');
      sub.querySelectorAll('i[class*="t-bg-"]').forEach((icon) => {
        const typeName = extractChipTypeName(icon);
        const slug = normalizeTypeSlug(typeName);
        icon.className = `t-img t-bg-${slug}`;
        icon.setAttribute('role', 'img');
        icon.setAttribute('aria-label', typeName);
        icon.setAttribute('title', typeName);
      });
    }
  });
}

const RAW_ARROW_ANY_RE = /[\u2190\u2192\u2197\u2794\u279c\u27f6]|(?<!-)->(?!>)|(?<!<)<-(?!-)/u;
const RAW_ARROW_EDGE_RE =
  /^\s*(?:[\u2190\u2192\u2197\u2794\u279c\u27f6]|<-|->)\s*|\s*(?:[\u2190\u2192\u2197\u2794\u279c\u27f6]|<-|->)\s*$/gu;
const RAW_ARROW_NUM_RANGE_RE = /(\d%?)\s*(?:[\u2192\u2794\u279c\u27f6]|->)\s*(\d)/gu;
const RAW_ARROW_INLINE_RE = /\s*(?:[\u2190\u2192\u2197\u2794\u279c\u27f6]|(?<!-)->(?!>)|(?<!<)<-(?!-))\s*/gu;

function cleanRawArrowText(raw: string): string {
  return raw
    .replaceAll(RAW_ARROW_NUM_RANGE_RE, '$1\u2013$2')
    .replaceAll(RAW_ARROW_EDGE_RE, '')
    .replaceAll(RAW_ARROW_INLINE_RE, ' · ');
}

/** Purges all raw Unicode and ASCII arrows from rendered walkthrough/guide text nodes. */
const REWARD_ITEM_SELECTOR = [
  '.v2-brief-cell.is-reward .v2-brief-val',
  '.v2-mb-ledger > div:last-child',
  '.ev-beat-rew',
  '.v2-tr-note',
  '.rt-note',
  '.mp-stat-rew .mp-stat-val',
  '.trainer-advice',
].join(', ');

const SKIP_AMBIGUOUS_ITEM_KEYS = new Set(['pass', 'stick', 'iron']);

let _rewardItemMatcherCache: {
  readonly count: number;
  readonly regex: RegExp;
  readonly lookup: ReadonlyMap<string, string>;
} | null = null;

function escapeRegexLiteral(s: string): string {
  return s.replaceAll(/[.*+?^${}()|[\]\\]/g, String.raw`\$&`);
}

function getRewardItemMatcher(): { readonly regex: RegExp; readonly lookup: ReadonlyMap<string, string> } | null {
  const keys = Object.keys(ITEMS_DB);
  if (keys.length === 0) {
    return null;
  }
  if (_rewardItemMatcherCache && _rewardItemMatcherCache.count === keys.length) {
    return _rewardItemMatcherCache;
  }
  const lookup = new Map<string, string>();
  for (const ik of keys) {
    const row = ITEMS_DB[ik];
    if (!row) {
      continue;
    }
    const name = String(row[0] || '').trim();
    if (!name) {
      continue;
    }
    if (/^(?:tm|hm)\d+$/i.test(ik)) {
      const tmMid = row[5];
      const mvName = tmMid ? String(MOVES[tmMid]?.[0] || '').trim() : '';
      if (mvName) {
        lookup.set(`${name} ${mvName}`.toLowerCase(), ik);
      }
      lookup.set(name.toLowerCase(), ik);
      continue;
    }
    if (name.length >= 4 && !SKIP_AMBIGUOUS_ITEM_KEYS.has(ik)) {
      lookup.set(name.toLowerCase(), ik);
    }
  }
  const patterns = [...lookup.keys()].sort((a, b) => b.length - a.length).map((k) => escapeRegexLiteral(k));
  if (patterns.length === 0) {
    return null;
  }
  const regex = new RegExp(`(^|[^A-Za-z0-9])(${patterns.join('|')})(?=$|[^A-Za-z0-9])`, 'gi');
  _rewardItemMatcherCache = { count: keys.length, regex, lookup };
  return _rewardItemMatcherCache;
}

export function linkifyRewardItemsInDom(root: GuideDomScope | null | undefined): void {
  if (!root || typeof NodeFilter === 'undefined') {
    return;
  }
  const matcher = getRewardItemMatcher();
  if (!matcher) {
    return;
  }
  const doc =
    'ownerDocument' in root && root.ownerDocument
      ? root.ownerDocument
      : typeof document !== 'undefined'
        ? document
        : null;
  if (!doc) {
    return;
  }
  collectMatching<HTMLElement>(root, REWARD_ITEM_SELECTOR).forEach((container) => {
    if (container.dataset['edItemsLinked'] === '1') {
      return;
    }
    const textNodes: Array<Text> = [];
    const walker = doc.createTreeWalker(container, NodeFilter.SHOW_TEXT);
    let cur = walker.nextNode();
    while (cur) {
      const parentEl = cur.parentElement;
      if (
        cur.nodeValue &&
        cur.nodeValue.trim().length >= 4 &&
        !parentEl?.closest('[data-item-link], [data-move-link], [data-ab-link], a, button, script, style') &&
        !(
          parentEl?.tagName === 'STRONG' &&
          parentEl.parentElement === container &&
          container.matches('.v2-mb-ledger > div')
        )
      ) {
        textNodes.push(cur as Text);
      }
      cur = walker.nextNode();
    }
    for (const tn of textNodes) {
      const raw = tn.nodeValue || '';
      matcher.regex.lastIndex = 0;
      let match = matcher.regex.exec(raw);
      if (!match) {
        continue;
      }
      const frag = doc.createDocumentFragment();
      let cursor = 0;
      while (match) {
        const prefix = match[1] || '';
        const matched = match[2] || '';
        const start = match.index + prefix.length;
        const end = start + matched.length;
        const ik = matcher.lookup.get(matched.toLowerCase());
        if (ik) {
          if (start > cursor) {
            frag.append(doc.createTextNode(raw.slice(cursor, start)));
          }
          const span = doc.createElement('span');
          span.className =
            'clk-inline v2-rew-item-link underline decoration-current/40 underline-offset-2 hover:text-primary hover:decoration-primary cursor-pointer transition-colors';
          span.setAttribute('role', 'button');
          span.setAttribute('tabindex', '0');
          span.setAttribute('data-item-link', ik);
          span.setAttribute('title', `Inspect ${matched}`);
          span.textContent = matched;
          frag.append(span);
          cursor = end;
        }
        match = matcher.regex.exec(raw);
      }
      if (cursor > 0) {
        if (cursor < raw.length) {
          frag.append(doc.createTextNode(raw.slice(cursor)));
        }
        tn.replaceWith(frag);
      }
    }
    container.dataset['edItemsLinked'] = '1';
  });
}

export function sanitizeRawArrowsInDom(root: GuideDomScope | null | undefined): void {
  if (!root || typeof NodeFilter === 'undefined') {
    return;
  }
  const doc =
    'ownerDocument' in root && root.ownerDocument
      ? root.ownerDocument
      : typeof document !== 'undefined'
        ? document
        : null;
  if (!doc) {
    return;
  }
  const walker = doc.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let node = walker.nextNode();
  while (node) {
    const val = node.nodeValue || '';
    if (val && RAW_ARROW_ANY_RE.test(val)) {
      const parentEl = node.parentElement;
      if (!parentEl?.closest('script, style, code, pre, textarea, .tc-corner')) {
        const next = cleanRawArrowText(val);
        if (next !== val) {
          node.nodeValue = next;
        }
      }
    }
    node = walker.nextNode();
  }
}

export function upgradeEditorialSpreads(
  root: GuideDomScope | null | undefined,
  ctx: EditorialScoutingContext,
): EditorialUpgradeResult {
  if (!root?.querySelectorAll) {
    return {
      hasPendingScout: false,
      upgradedBossSpreads: 0,
      injectedTrainerPortraits: 0,
      upgradedRouteFolios: 0,
    };
  }

  // A. Chapter Openers: merge .ch-banner and lead prose into ONE unified Obsidian V2 Chapter Card, then upgrade any standalone boss chips
  collectMatching<HTMLElement>(root, 'section.chapter').forEach((ch) => {
    upgradeChapterPlateV2(ch);
  });
  upgradeChapterBossChips(root);

  // B. Milestone Boss Spreads (.boss-spread.milestone-page): Full 1:1 v2 2-Page Magazine Spread
  const hasPendingScout = !ctx.dataReady;
  let upgradedBossSpreads = 0;
  let injectedTrainerPortraits = 0;

  collectMatching<HTMLElement>(root, '.boss-spread.milestone-page').forEach((spread) => {
    const wasUpgraded = spread.dataset['edV2Boss'] === '1';
    upgradeBossSpreadV2(spread, ctx);
    if (!wasUpgraded && spread.dataset['edV2Boss'] === '1') {
      upgradedBossSpreads += 1;
    }
    if (spread.querySelector('.v2-trainer-cutout')) {
      injectedTrainerPortraits += 1;
    }
  });

  // C. Rival Showdowns (.sd-card): Full 1:1 v2 Diagonal Confrontation Spread
  const activeStarter = typeof document !== 'undefined' ? document.documentElement.dataset['starter'] : undefined;
  const normalizedStarter =
    activeStarter === 'snivy' || activeStarter === 'tepig' || activeStarter === 'oshawott' ? activeStarter : undefined;
  collectMatching<HTMLElement>(root, '.sd-card').forEach((card) => {
    upgradeRivalSpreadV2(card, normalizedStarter ? { ...ctx, activeStarter: normalizedStarter } : ctx);
    if (card.querySelector('.v2-hugh-art')) {
      injectedTrainerPortraits += 1;
    }
  });
  syncStarterConfrontationBanners(root, activeStarter);

  // D. Route Cartographic Folios (.route-spread): Full 1:1 v2 Pixel Atlas + Hairline Key + 2x2 Encounters + Trainers
  let upgradedRouteFolios = 0;
  collectMatching<HTMLElement>(root, '.route-spread').forEach((routeSpread) => {
    const wasUpgraded = routeSpread.dataset['edV2Route'] === '1';
    upgradeRouteFolioV2(routeSpread);
    if (!wasUpgraded && routeSpread.dataset['edV2Route'] === '1') {
      upgradedRouteFolios += 1;
    }
  });

  // E. Legendary Climax Spreads (.leg-dex-card & featured legendary .gift-page.is-static)
  upgradeLegendarySpreadsV2(root);

  // F. Walkthrough Extras (Starter Triptych, Gift/Static Plates, Mini-Bosses, PokéMarts, Area Encounters, Route Trainers, Checklists, Story Beats)
  upgradeWalkthroughExtrasV2(root, normalizedStarter ? { ...ctx, activeStarter: normalizedStarter } : ctx);

  // G. Hero Action Pills safety sweep + item reward links + universal raw-arrow purge
  upgradeHeroActionPills(root);
  linkifyRewardItemsInDom(root);
  sanitizeRawArrowsInDom(root);

  return {
    hasPendingScout,
    upgradedBossSpreads,
    injectedTrainerPortraits,
    upgradedRouteFolios,
  };
}
