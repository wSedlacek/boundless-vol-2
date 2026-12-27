import { aspertia, usesAspertia } from './aspertia';
import { upgradeTrackerActionPill } from '../components/guide/action-pill';
import { formatMovePower } from '../components/guide/battle-moves';
import { battleHeader, dossierButton, starterSwitch, syncStarterSwitch } from '../components/guide/battle-header';
import { BLANK_GIF, MON_IMG, TR_SPR_IMG, TYPES, TYPE_EFF, esc, typeIconHtml } from '../assets';
import { isElement, isHtmlElement } from '../dom-guards';
import {
  ART_BY_NATIONAL_DEX,
  EDITORIAL_ART_CATALOG,
  TRAINER_PORTRAIT_ART,
  getEditorialArtUrl,
  getTrainerArtUrl,
  resolveTrainerArtSlugs,
} from '../editorial-art';
import type { EditorialArtEntry, EditorialArtSlug } from '../editorial-art';
import {
  computeV2WeaknessHeat,
  extractPlaybookPlans,
  rosterPlaybook,
  parseMonCardsFromDom,
  mountRoster,
  releaseRosters,
  renderV2StandalonePlaybookHtml,
  resolveRosterFromContext,
} from './editorial-bosses';
import type { EditorialHydrationContext, V2RosterMon } from './editorial-bosses';
import type { Difficulty } from '../types';

type RivalStarterChoice = 'snivy' | 'tepig' | 'oshawott';

interface StarterPalette {
  readonly starterColor: string;
  readonly counterColor: string;
  readonly youType: string;
  readonly youName: string;
  readonly youArtSlug: EditorialArtSlug;
  readonly youMidName: string;
  readonly youMidArtSlug: EditorialArtSlug;
  readonly youEvolvedName: string;
  readonly youEvolvedArtSlug: EditorialArtSlug;
  readonly counterName: string;
  readonly counterType: string;
  readonly counterArtSlug: EditorialArtSlug;
  readonly counterAbility: string;
}

interface RivalBranchData {
  readonly tid: string;
  readonly mons: ReadonlyArray<V2RosterMon>;
}

interface RivalStaticRosterGroup {
  readonly label: string;
  readonly tid: string;
  readonly mons: ReadonlyArray<V2RosterMon>;
}

interface ExtractedRivalCard {
  readonly cardId: string;
  readonly rawTitle: string;
  readonly displayTitle: string;
  readonly bleedWord: string;
  readonly kickerLead: string;
  readonly kickerSub: string;
  readonly subtitle: string;
  readonly storyHtml: string;
  readonly bulletTexts: ReadonlyArray<string>;
  readonly tipText: string;
  readonly winCondition?: string | undefined;
  readonly trainerSlugs: ReadonlyArray<string>;
  readonly allyTrainerSlug: string | null;
  readonly isTagBattle: boolean;
  readonly isDoubleOrMulti: boolean;
  readonly isPlasmaGruntsOpponent: boolean;
  readonly allyTitle: string;
  readonly enemyTitle: string;
  readonly fallbackPortraitSrc: string;
  readonly fallbackPortraits: ReadonlyArray<{ readonly src: string; readonly alt: string }>;
  readonly allyFallbackPortraitSrc: string;
  readonly starterGroup?: string;
  readonly hasStarterBranch: boolean;
  readonly isRivalMilestone: boolean;
  readonly defaultTid: string;
  readonly branches: Readonly<Record<RivalStarterChoice, RivalBranchData>>;
  readonly staticMons: ReadonlyArray<V2RosterMon>;
  readonly staticGroups: ReadonlyArray<RivalStaticRosterGroup>;
  readonly playbookHtml: string;
}

interface StarterSyncWindow {
  readonly setStarter: (st: string, anchorEl?: Element | null) => void;
}

const STARTER_PALETTES: Readonly<Record<RivalStarterChoice, StarterPalette>> = {
  snivy: {
    starterColor: '#4ade80',
    counterColor: '#fb923c',
    youType: 'GRASS',
    youName: 'Snivy',
    youArtSlug: 'snivy',
    youMidName: 'Servine',
    youMidArtSlug: 'servine',
    youEvolvedName: 'Serperior',
    youEvolvedArtSlug: 'serperior',
    counterName: 'Tepig',
    counterType: 'FIRE',
    counterArtSlug: 'tepig',
    counterAbility: 'Blaze',
  },
  tepig: {
    starterColor: '#fb923c',
    counterColor: '#60a5fa',
    youType: 'FIRE',
    youName: 'Tepig',
    youArtSlug: 'tepig',
    youMidName: 'Pignite',
    youMidArtSlug: 'pignite',
    youEvolvedName: 'Emboar',
    youEvolvedArtSlug: 'emboar',
    counterName: 'Oshawott',
    counterType: 'WATER',
    counterArtSlug: 'oshawott',
    counterAbility: 'Torrent',
  },
  oshawott: {
    starterColor: '#60a5fa',
    counterColor: '#4ade80',
    youType: 'WATER',
    youName: 'Oshawott',
    youArtSlug: 'oshawott',
    youMidName: 'Dewott',
    youMidArtSlug: 'dewott',
    youEvolvedName: 'Samurott',
    youEvolvedArtSlug: 'samurott',
    counterName: 'Snivy',
    counterType: 'GRASS',
    counterArtSlug: 'snivy',
    counterAbility: 'Overgrow',
  },
};

const rivalCardStore = new WeakMap<HTMLElement, ExtractedRivalCard>();

function isWindowWithStarterSync(w: Window | StarterSyncWindow): w is StarterSyncWindow {
  return 'setStarter' in w && typeof w.setStarter === 'function';
}

function isStarterChoice(val: string | undefined): val is RivalStarterChoice {
  return val === 'snivy' || val === 'tepig' || val === 'oshawott';
}

function cleanText(raw: string | null | undefined): string {
  return String(raw ?? '')
    .replaceAll('\u00a0', ' ')
    .replaceAll(/\s+/g, ' ')
    .trim();
}

function resolveChosenStarter(ctx?: EditorialHydrationContext): RivalStarterChoice | null {
  if (ctx?.activeStarter === 'none') {
    return null;
  }
  if (isStarterChoice(ctx?.activeStarter)) {
    return ctx.activeStarter;
  }
  if (typeof document !== 'undefined') {
    const ds = document.documentElement.dataset['starter'];
    if (isStarterChoice(ds)) {
      return ds;
    }
  }
  return null;
}

function buildStarterPickerGateHtml(data: ExtractedRivalCard): string {
  const choices: ReadonlyArray<{
    readonly key: RivalStarterChoice;
    readonly name: string;
    readonly typeLabel: string;
    readonly typeSlug: string;
    readonly oppName: string;
  }> = [
    { key: 'snivy', name: 'Snivy', typeLabel: 'GRASS', typeSlug: 'grass', oppName: 'Tepig' },
    { key: 'tepig', name: 'Tepig', typeLabel: 'FIRE', typeSlug: 'fire', oppName: 'Oshawott' },
    { key: 'oshawott', name: 'Oshawott', typeLabel: 'WATER', typeSlug: 'water', oppName: 'Snivy' },
  ];
  const cardsHtml = choices
    .map((c) => (usesAspertia(data.starterGroup) ? { ...c, name: aspertia[c.key].label } : c))
    .map(
      (c) =>
        `<button type="button" class="v2-sg-opt appearance-none border-0 bg-card hover:bg-[var(--surface-elevated)] p-3.5 flex flex-col items-center gap-2 text-center cursor-pointer transition-colors" data-st="${c.key}" data-v2-pick-starter="${c.key}">` +
        `<img class="w-20 h-20 object-contain drop-shadow-[0_6px_12px_rgba(0,0,0,0.45)]" src="${esc(getEditorialArtUrl(c.name.toLowerCase()))}" alt="${esc(c.name)}" width="80" height="80" loading="lazy" decoding="async">` +
        `<span class="font-bold text-[13.5px] text-foreground leading-tight">${esc(c.name)}</span>` +
        typeIconHtml(c.typeLabel, c.typeSlug) +
        `<span class="font-mono text-[9.5px] font-bold uppercase tracking-[0.06em] text-muted-foreground">vs. ${esc(data.branches[c.key].mons.find((mon) => mon.isAce)?.name ?? c.oppName)}</span>` +
        '</button>',
    )
    .join('');

  return (
    '<div class="v2-starter-gate col-start-1 row-start-1 z-20 bg-background flex flex-col items-center justify-center p-5 sm:p-6 gap-4 text-center" data-v2-starter-gate="1">' +
    '<div class="flex flex-col items-center gap-1.5 max-w-[46ch]">' +
    `<span class="font-mono text-[9px] font-bold uppercase tracking-[0.14em] text-milestone-fg">SELECT YOUR STARTER · ${esc(data.displayTitle.toUpperCase())}</span>` +
    '<h3 class="m-0 [font-family:var(--font-display)] text-[22px] sm:text-[26px] font-extrabold tracking-[-0.025em] leading-[1.1] text-foreground">Which starter did you pick?</h3>' +
    '<p class="m-0 text-[12px] leading-[1.5] text-muted-foreground">Pick your starter to see the opposing teams and battle advice for this campaign.</p>' +
    '</div>' +
    `<div class="grid grid-cols-3 gap-px bg-[var(--border)] border border-border rounded-[6px] overflow-hidden w-full max-w-[540px]">${cardsHtml}</div>` +
    '</div>'
  );
}

function setStarterGateLocked(card: HTMLElement, locked: boolean): void {
  card.dataset['starterLocked'] = locked ? '1' : '0';
  const gate = card.querySelector<HTMLElement>('[data-v2-starter-gate]');
  const body = card.querySelector<HTMLElement>('[data-v2-rival-stage-body]');
  if (gate) {
    gate.hidden = !locked;
  }
  if (body) {
    body.classList.toggle('invisible', locked);
    body.classList.toggle('pointer-events-none', locked);
    body.classList.toggle('select-none', locked);
    if (locked) {
      body.setAttribute('aria-hidden', 'true');
    } else {
      body.removeAttribute('aria-hidden');
    }
  }
  if (locked) {
    syncStarterSwitch(card, '');
  }
}

function resolveActiveDiff(ctx?: EditorialHydrationContext): Difficulty {
  if (ctx?.activeDiff === 'easy' || ctx?.activeDiff === 'challenge' || ctx?.activeDiff === 'normal') {
    return ctx.activeDiff;
  }
  if (typeof document !== 'undefined') {
    const raw = document.documentElement.dataset['diff'];
    if (raw === 'easy' || raw === 'challenge') {
      return raw;
    }
  }
  return 'normal';
}

function deriveBleedWord(rawTitle: string, trainerSlug: string | null): string {
  if (trainerSlug) {
    return trainerSlug.toUpperCase();
  }
  const stripped = rawTitle
    .replace(/^(?:Rival|Boss|King|Admin|Scientist|Sage|Wanderer|Team)\s+/i, '')
    .replace(/\s*#\d+.*$/, '')
    .replace(/\s*\([^)]*\)\s*$/, '')
    .trim();
  const firstWord = stripped.split(/[\s&/]+/)[0] || rawTitle || 'RIVAL';
  return firstWord.toUpperCase();
}

function deriveDisplayTitle(rawTitle: string): string {
  return rawTitle.replace(/^Rival\s+/i, '').trim() || rawTitle || 'Rival Showdown';
}

function parseKickerParts(rawKicker: string): { readonly lead: string; readonly sub: string } {
  const normalized = rawKicker.replaceAll(/\s*(?:→|->)\s*/g, ' · ');
  const parts = normalized
    .split(/\s*·\s*/)
    .map((p) => p.trim())
    .filter(Boolean);
  const lead = (parts[0] || 'RIVAL SHOWDOWN').toUpperCase();
  const deduped: Array<string> = [];
  for (let i = 1; i < parts.length; i++) {
    const p = parts[i];
    if (!p) {
      continue;
    }
    const upper = p.toUpperCase();
    if (!deduped.includes(upper)) {
      deduped.push(upper);
    }
  }
  return {
    lead,
    sub: deduped.length > 0 ? `· ${deduped.join(' · ')}` : '',
  };
}

function lookupEditorialArtByMon(mon: V2RosterMon | undefined): EditorialArtEntry | undefined {
  if (!mon) {
    return undefined;
  }
  if (ART_BY_NATIONAL_DEX[mon.nationalDex]) {
    return ART_BY_NATIONAL_DEX[mon.nationalDex];
  }
  const cleanName = mon.name
    .toLowerCase()
    .replaceAll(/[^a-z0-9]+/g, '-')
    .replaceAll(/^-|-$/g, '');
  if (cleanName && Object.hasOwn(EDITORIAL_ART_CATALOG, cleanName)) {
    return EDITORIAL_ART_CATALOG[cleanName as EditorialArtSlug];
  }
  const lowerName = mon.name.trim().toLowerCase();
  for (const entry of Object.values(EDITORIAL_ART_CATALOG)) {
    if (entry.name.toLowerCase() === lowerName) {
      return entry;
    }
  }
  return undefined;
}

function resolveAllCardTrainerSlugs(
  card: HTMLElement,
  rawTitle: string,
  subtitle: string,
  trkKey: string,
  isTagBattle: boolean,
): Array<string> {
  const candidates: Array<string> = [rawTitle, subtitle];
  const selector = isTagBattle ? '.mode-hdr' : '.sd-port-q[title], .sd-port-single[title], .mode-hdr';
  card.querySelectorAll<HTMLElement>(selector).forEach((el) => {
    const t = cleanText(el.getAttribute('title') || el.textContent);
    if (t) {
      candidates.push(t);
    }
  });
  if (trkKey) {
    candidates.push(trkKey);
  }
  const resolved: Array<string> = [];
  for (const cand of candidates) {
    if (!cand) {
      continue;
    }
    for (const slug of resolveTrainerArtSlugs(cand)) {
      if (!resolved.includes(slug)) {
        resolved.push(slug);
      }
      if (resolved.length >= 2) {
        return resolved;
      }
    }
  }
  return resolved;
}

function extractRivalCardData(card: HTMLElement, ctx?: EditorialHydrationContext): ExtractedRivalCard {
  const cardId = card.id || 'rival';
  const rawTitle =
    cleanText(card.querySelector('.sd-id-text h3, .sd-title, .stk-ttl-txt')?.textContent) || 'Rival Showdown';
  const subtitle = cleanText(card.querySelector('.sd-sub')?.textContent).replaceAll(/\s*(?:→|->)\s*/g, ' · ');
  const rawKicker =
    cleanText(card.querySelector('.sd-kicker')?.textContent) ||
    (subtitle ? `RIVAL SHOWDOWN · ${subtitle}` : 'RIVAL SHOWDOWN');
  const kickerParts = parseKickerParts(rawKicker);

  const trkKey = card.querySelector<HTMLElement>('input.trk-cb[data-trk]')?.dataset['trk'] || '';
  const tagMatch = /^you\s*(?:&|\+|and)\s+([^v]+?)\s+vs\.?\s+(.+)$/i.exec(subtitle || rawTitle);
  const isTagBattle =
    Boolean(tagMatch) ||
    /\btag\s+battle\b/i.test(`${rawTitle} ${subtitle} ${rawKicker}`) ||
    /\byou\s*(?:&|\+|and)\s+hugh\b/i.test(`${rawTitle} ${subtitle}`);
  const allyNameRaw =
    tagMatch?.[1]?.trim() || (/\bhugh\b/i.test(`${rawTitle} ${subtitle}`) && isTagBattle ? 'Hugh' : '');
  const enemyNameRaw = tagMatch?.[2]?.trim() || '';
  const allyTitle = isTagBattle ? (allyNameRaw ? `You & ${allyNameRaw}` : 'You & Ally') : '';
  const rawEnemyTitle = isTagBattle ? enemyNameRaw || deriveDisplayTitle(rawTitle) : '';
  const allySlugs = allyNameRaw ? resolveTrainerArtSlugs(allyNameRaw) : [];
  const allyTrainerSlug = isTagBattle ? (allySlugs[0] ?? null) : null;

  const portLink = card.querySelector<HTMLElement>('[data-trainer-link]');
  const defaultTid =
    portLink?.dataset['trainerLink'] ||
    card.querySelector<HTMLElement>('.mode-hdr[data-trainer-link]')?.dataset['trainerLink'] ||
    '';

  const svRaw = portLink?.dataset['trSv'] || '';
  const svParts = svRaw
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);

  const diff = resolveActiveDiff(ctx);
  const hasStarterBranch = Boolean(card.querySelector('.stvar-wrap'));
  const isRivalMilestone = card.classList.contains('sd-rival-ms');

  const fmtParts: Array<string> = [];
  card.querySelectorAll<HTMLElement>('.fmt-pill').forEach((el) => {
    const t = cleanText(el.textContent);
    if (t) {
      fmtParts.push(t);
    }
  });
  const formatLabel = fmtParts.join(' ');
  const isDoubleOrMulti =
    isTagBattle ||
    /\b(?:double|multi|tag)\b/i.test(`${formatLabel} ${rawTitle} ${subtitle} ${rawKicker}`) ||
    /\bingo\s*(?:&|\+|and)\s*emmet\b/i.test(rawTitle);

  const staticBlocks = !hasStarterBranch ? [...card.querySelectorAll<HTMLElement>('.mode-block')] : [];
  const staticGroups: Array<RivalStaticRosterGroup> = [];
  for (let i = 0; i < staticBlocks.length; i++) {
    const block = staticBlocks[i];
    if (!block) {
      continue;
    }
    const hdr = block.querySelector<HTMLElement>('.mode-hdr');
    const blockTid = hdr?.dataset['trainerLink'] || (i === 0 ? defaultTid : '');
    const blockLabel = cleanText(hdr?.querySelector('span')?.textContent || hdr?.textContent) || rawTitle;
    const domMons = parseMonCardsFromDom(block);
    const hydrated = resolveRosterFromContext(blockTid, diff, ctx, domMons);
    if (hydrated.length > 0) {
      staticGroups.push({ label: blockLabel, tid: blockTid, mons: hydrated });
    }
  }
  const staticDomMons = staticBlocks[0] ? parseMonCardsFromDom(staticBlocks[0]) : [];
  const staticMons = staticGroups[0]?.mons ?? resolveRosterFromContext(defaultTid, diff, ctx, staticDomMons);

  const titleSubCombined = `${rawTitle} ${subtitle} ${rawEnemyTitle}`;
  const namesNamedPlasmaLeader = /\b(?:colress|ghetsis|zinzolin|shadow\s+triad|rood)\b/i.test(titleSubCombined);
  const allGroupsPlasmaGrunts =
    staticGroups.length > 0 && staticGroups.every((g) => /team\s+plasma\s+grunt/i.test(g.label));
  const isPlasmaGruntsOpponent =
    allGroupsPlasmaGrunts ||
    (!namesNamedPlasmaLeader &&
      /\bteam\s+plasma\b/i.test(`${rawEnemyTitle} ${subtitle}`) &&
      (isTagBattle || staticGroups.length > 0));

  const enemyTitle =
    isPlasmaGruntsOpponent && rawEnemyTitle && !/\bgrunts?\b/i.test(rawEnemyTitle)
      ? `${rawEnemyTitle} ${staticGroups.length >= 2 ? 'Grunts' : 'Grunt'}`
      : rawEnemyTitle;

  const rawTrainerSlugs = isPlasmaGruntsOpponent
    ? []
    : resolveAllCardTrainerSlugs(card, rawTitle, subtitle, trkKey, isTagBattle);
  const trainerSlugs = isTagBattle ? rawTrainerSlugs.filter((slug) => slug !== allyTrainerSlug) : rawTrainerSlugs;
  const primaryTrainerSlug = trainerSlugs[0] ?? null;

  const portImgs = [...card.querySelectorAll<HTMLImageElement>('.sd-port-img')];
  const fallbackPortraits: Array<{ readonly src: string; readonly alt: string }> = [];
  for (const img of portImgs) {
    const src = img.getAttribute('src') || '';
    if (src) {
      fallbackPortraits.push({ src, alt: cleanText(img.alt) || rawTitle });
    }
  }
  let fallbackPortraitSrc = isPlasmaGruntsOpponent ? '' : portImgs[0]?.getAttribute('src') || '';
  let allyFallbackPortraitSrc = '';
  if (isTagBattle && portImgs.length > 0) {
    const enemyImg = portImgs.find((img) => {
      const lbl = cleanText(img.alt || img.closest<HTMLElement>('[title]')?.getAttribute('title') || '');
      return !allyNameRaw || !lbl.toLowerCase().includes(allyNameRaw.toLowerCase());
    });
    const allyImg = portImgs.find((img) => {
      const lbl = cleanText(img.alt || img.closest<HTMLElement>('[title]')?.getAttribute('title') || '');
      return Boolean(allyNameRaw) && lbl.toLowerCase().includes(allyNameRaw.toLowerCase());
    });
    allyFallbackPortraitSrc = allyImg?.getAttribute('src') || '';
    fallbackPortraitSrc = isPlasmaGruntsOpponent ? '' : enemyImg?.getAttribute('src') || '';
  }

  const storyEl = card.querySelector<HTMLElement>('.sd-story');
  const storyHtml = storyEl?.innerHTML.trim() || (subtitle ? esc(subtitle) : 'Prepare for a pivotal rival clash.');

  const bulletTexts: Array<string> = [];
  card.querySelectorAll('.sd-bul li').forEach((li) => {
    const txt = cleanText(li.textContent);
    if (txt) {
      bulletTexts.push(txt);
    }
  });

  const tipEl = card.querySelector<HTMLElement>('.sd-tip');
  const tipText = tipEl
    ? cleanText(tipEl.textContent)
        .replace(/^Battle\s+tip\s*/i, '')
        .trim()
    : '';

  const solBoxes = [...card.querySelectorAll<HTMLElement>('.sol-box')];
  const playbookBlocks: Array<string> = [];
  solBoxes.forEach((solBox, idx) => {
    const plans = extractPlaybookPlans(solBox);
    if (plans.length > 0) {
      const hdrText =
        cleanText(solBox.querySelector('.sol-hdr span')?.textContent)
          .replace(/^Verified\s+Strategy\s*(?:&|and)?\s*Counterplay$/i, 'STRATEGY PLAYBOOK')
          .toUpperCase() || 'STRATEGY PLAYBOOK';
      playbookBlocks.push(renderV2StandalonePlaybookHtml(plans, `${cardId}-pb-${idx}`, hdrText, false));
    }
  });
  const playbookHtml = playbookBlocks.join('');

  const buildBranch = (st: RivalStarterChoice, svIdx: number): RivalBranchData => {
    const pane = card.querySelector<HTMLElement>(`.stvar-pane.stvar-${st}`);
    const paneTid =
      pane?.querySelector<HTMLElement>('.mode-hdr[data-trainer-link]')?.dataset['trainerLink'] ||
      svParts[svIdx] ||
      defaultTid;
    const domMons = pane ? parseMonCardsFromDom(pane) : staticDomMons;
    const hydrated = resolveRosterFromContext(paneTid, diff, ctx, domMons);
    return { tid: paneTid, mons: hydrated };
  };

  const branches: Record<RivalStarterChoice, RivalBranchData> = {
    snivy: buildBranch('snivy', 0),
    tepig: buildBranch('tepig', 1),
    oshawott: buildBranch('oshawott', 2),
  };

  return {
    cardId,
    rawTitle,
    displayTitle: isTagBattle && enemyTitle ? enemyTitle : deriveDisplayTitle(rawTitle),
    bleedWord: deriveBleedWord(isTagBattle && enemyTitle ? enemyTitle : rawTitle, primaryTrainerSlug),
    kickerLead: kickerParts.lead,
    kickerSub: kickerParts.sub,
    subtitle,
    storyHtml,
    bulletTexts,
    tipText,
    trainerSlugs,
    allyTrainerSlug,
    isTagBattle,
    isDoubleOrMulti,
    isPlasmaGruntsOpponent,
    allyTitle,
    enemyTitle,
    fallbackPortraitSrc,
    fallbackPortraits,
    allyFallbackPortraitSrc,
    hasStarterBranch,
    isRivalMilestone,
    defaultTid,
    branches,
    staticMons,
    staticGroups,
    playbookHtml,
  };
}

interface TagAllyLeadInfo {
  readonly name: string;
  readonly monKey: string;
  readonly src: string;
  readonly alt: string;
  readonly isPixel: boolean;
  readonly subline: string;
}

function getDualLeads(data: ExtractedRivalCard, mons: ReadonlyArray<V2RosterMon>): Array<V2RosterMon> {
  if (!data.isDoubleOrMulti) {
    return [];
  }
  if (!data.hasStarterBranch && data.staticGroups.length >= 2) {
    const leads: Array<V2RosterMon> = [];
    for (const group of data.staticGroups) {
      const lead = group.mons[0];
      if (lead) {
        leads.push(lead);
      }
      if (leads.length >= 2) {
        return leads;
      }
    }
  }
  const first = mons[0];
  const second = mons[1];
  if (first && second) {
    return [first, second];
  }
  return [];
}

function getAllOpponentMons(data: ExtractedRivalCard, starter: RivalStarterChoice): ReadonlyArray<V2RosterMon> {
  if (!data.hasStarterBranch && data.staticGroups.length >= 2) {
    const all: Array<V2RosterMon> = [];
    for (const group of data.staticGroups) {
      for (const mon of group.mons) {
        all.push(mon);
      }
    }
    return all;
  }
  return getMonsForStarter(data, starter);
}

function resolveTagAllyLead(
  data: ExtractedRivalCard,
  chosenStarter: RivalStarterChoice | null,
): TagAllyLeadInfo | null {
  if (!data.isTagBattle || data.allyTrainerSlug !== 'hugh') {
    return null;
  }
  if (!chosenStarter) {
    const monKey = '559_f0';
    const scraggyArt = ART_BY_NATIONAL_DEX[559];
    if (scraggyArt) {
      return {
        name: 'Scraggy',
        monKey,
        src: getEditorialArtUrl(scraggyArt.slug),
        alt: "Hugh's Scraggy",
        isPixel: false,
        subline: "HUGH'S LEAD · SCRAGGY",
      };
    }
    return {
      name: 'Scraggy',
      monKey,
      src: MON_IMG[monKey] || BLANK_GIF,
      alt: "Hugh's Scraggy",
      isPixel: true,
      subline: "HUGH'S LEAD · SCRAGGY",
    };
  }

  const combinedNotes = `${data.bulletTexts.join(' ')} ${data.storyHtml}`;
  const starterLvMatch = /\blv\.?\s*(\d+)\s+starter\b/i.exec(combinedNotes);
  let refLv = starterLvMatch?.[1] ? Number.parseInt(starterLvMatch[1], 10) : 0;
  if (!Number.isFinite(refLv) || refLv <= 0) {
    for (const group of data.staticGroups) {
      for (const mon of group.mons) {
        if (mon.lv > refLv) {
          refLv = mon.lv;
        }
      }
    }
  }

  const stage: 'base' | 'mid' | 'final' = refLv >= 36 ? 'final' : refLv >= 17 || refLv === 0 ? 'mid' : 'base';

  const hughStarterMap: Readonly<
    Record<
      RivalStarterChoice,
      Readonly<
        Record<
          'base' | 'mid' | 'final',
          {
            readonly name: string;
            readonly nationalDex: number;
            readonly monKey: string;
            readonly artSlug?: EditorialArtSlug;
          }
        >
      >
    >
  > = {
    snivy: {
      base: { name: 'Tepig', nationalDex: 498, monKey: '498_f0', artSlug: 'tepig' },
      mid: { name: 'Pignite', nationalDex: 499, monKey: '499_f0' },
      final: { name: 'Emboar', nationalDex: 500, monKey: '500_f0', artSlug: 'emboar' },
    },
    tepig: {
      base: { name: 'Oshawott', nationalDex: 501, monKey: '501_f0', artSlug: 'oshawott' },
      mid: { name: 'Dewott', nationalDex: 502, monKey: '502_f0' },
      final: { name: 'Samurott', nationalDex: 503, monKey: '503_f0', artSlug: 'samurott' },
    },
    oshawott: {
      base: { name: 'Snivy', nationalDex: 495, monKey: '495_f0', artSlug: 'snivy' },
      mid: { name: 'Servine', nationalDex: 496, monKey: '496_f0' },
      final: { name: 'Serperior', nationalDex: 497, monKey: '497_f0', artSlug: 'serperior' },
    },
  };

  const entry = hughStarterMap[chosenStarter][stage];
  const resolvedSlug = entry.artSlug ?? ART_BY_NATIONAL_DEX[entry.nationalDex]?.slug;
  if (resolvedSlug) {
    return {
      name: entry.name,
      monKey: entry.monKey,
      src: getEditorialArtUrl(resolvedSlug),
      alt: `Hugh's ${entry.name}`,
      isPixel: false,
      subline: `HUGH'S LEAD · ${entry.name.toUpperCase()}`,
    };
  }
  return {
    name: entry.name,
    monKey: entry.monKey,
    src: MON_IMG[entry.monKey] || BLANK_GIF,
    alt: `Hugh's ${entry.name}`,
    isPixel: true,
    subline: `HUGH'S LEAD · ${entry.name.toUpperCase()}`,
  };
}

function getTagAllyLeadImgClasses(isPixel: boolean): string {
  return isPixel
    ? 'v2-mon-cut v2-tag-ally-mon ed-pixel-sprite [image-rendering:pixelated]'
    : 'v2-mon-cut v2-tag-ally-mon';
}

function buildPlasmaGruntsArtHtml(isDuo: boolean): string {
  const hasPlasmaM = Object.hasOwn(TRAINER_PORTRAIT_ART, 'plasma-grunt-m');
  const hasPlasmaF = Object.hasOwn(TRAINER_PORTRAIT_ART, 'plasma-grunt-f');
  if (isDuo && hasPlasmaM && hasPlasmaF) {
    const entryM = TRAINER_PORTRAIT_ART['plasma-grunt-m'];
    const entryF = TRAINER_PORTRAIT_ART['plasma-grunt-f'];
    return (
      `<img class="v2-hugh-art is-duo-secondary" src="${esc(getTrainerArtUrl('plasma-grunt-m'))}" alt="${esc(entryM?.name || 'Team Plasma Grunt')}" width="${entryM?.width ?? 180}" height="${entryM?.height ?? 360}" loading="lazy" decoding="async" onerror="this.hidden=true">` +
      `<img class="v2-hugh-art is-duo-primary" src="${esc(getTrainerArtUrl('plasma-grunt-f'))}" alt="${esc(entryF?.name || 'Team Plasma Grunt')}" width="${entryF?.width ?? 180}" height="${entryF?.height ?? 360}" loading="lazy" decoding="async" onerror="this.hidden=true">`
    );
  }
  if (!isDuo && hasPlasmaM) {
    const entryM = TRAINER_PORTRAIT_ART['plasma-grunt-m'];
    return `<img class="v2-hugh-art" src="${esc(getTrainerArtUrl('plasma-grunt-m'))}" alt="${esc(entryM?.name || 'Team Plasma Grunt')}" width="${entryM?.width ?? 180}" height="${entryM?.height ?? 360}" loading="lazy" decoding="async" onerror="this.hidden=true">`;
  }

  const gruntMaleSrc = TR_SPR_IMG['149'] || BLANK_GIF;
  if (isDuo) {
    const gruntFemaleSrc = TR_SPR_IMG['150'] || BLANK_GIF;
    return (
      `<img class="v2-plasma-grunt is-duo-secondary ed-pixel-sprite [image-rendering:pixelated]" src="${esc(gruntMaleSrc)}" data-trspr="149" alt="Team Plasma Grunt" width="156" height="156" loading="lazy" decoding="async">` +
      `<img class="v2-plasma-grunt is-duo-primary ed-pixel-sprite [image-rendering:pixelated]" src="${esc(gruntFemaleSrc)}" data-trspr="150" alt="Team Plasma Grunt" width="156" height="156" loading="lazy" decoding="async">`
    );
  }
  return `<img class="v2-plasma-grunt ed-pixel-sprite [image-rendering:pixelated]" src="${esc(gruntMaleSrc)}" data-trspr="149" alt="Team Plasma Grunt" width="156" height="156" loading="lazy" decoding="async">`;
}

function buildTagOpponentLeadsHtml(leads: ReadonlyArray<V2RosterMon>): string {
  if (leads.length === 0) {
    return '';
  }
  const imgs = leads
    .slice(0, 2)
    .map((mon, idx) => {
      const editorialArt = lookupEditorialArtByMon(mon);
      const staggerCls = idx === 0 ? 'is-lead-a' : 'is-lead-b';
      if (editorialArt) {
        return `<img class="v2-tag-opp-mon ${staggerCls}" src="${esc(getEditorialArtUrl(editorialArt.slug))}" alt="${esc(mon.name)}" width="104" height="104" loading="lazy" decoding="async">`;
      }
      const spr = mon.monKey ? MON_IMG[mon.monKey] || BLANK_GIF : BLANK_GIF;
      const monAttr = mon.monKey ? ` data-mon="${esc(mon.monKey)}"` : '';
      return `<img class="v2-tag-opp-mon ed-pixel-sprite [image-rendering:pixelated] ${staggerCls}" src="${esc(spr)}"${monAttr} alt="${esc(mon.name)}" width="104" height="104" loading="lazy" decoding="async">`;
    })
    .join('');
  return `<div class="v2-tag-opp-leads" data-v2-tag-opp-leads="1">${imgs}</div>`;
}

function getMonsForStarter(data: ExtractedRivalCard, starter: RivalStarterChoice): ReadonlyArray<V2RosterMon> {
  if (data.hasStarterBranch) {
    return data.branches[starter].mons;
  }
  return data.staticMons;
}

function getTidForStarter(data: ExtractedRivalCard, starter: RivalStarterChoice): string {
  if (data.hasStarterBranch) {
    return data.branches[starter].tid || data.defaultTid;
  }
  return data.defaultTid;
}

function playerPalette(data: ExtractedRivalCard, starter: RivalStarterChoice) {
  const palette = STARTER_PALETTES[starter];
  if (!usesAspertia(data.starterGroup)) {
    return palette;
  }
  const { label, evolved, mid } = aspertia[starter];
  return {
    ...palette,
    youName: label,
    youArtSlug: aspertia[starter].slug,
    youMidName: mid,
    youMidArtSlug: aspertia[starter].midSlug,
    youEvolvedName: evolved,
    youEvolvedArtSlug: aspertia[starter].finalSlug,
  };
}

function resolvePlayerStarterArt(
  palette: StarterPalette,
  mons: ReadonlyArray<V2RosterMon>,
): { readonly src: string; readonly alt: string; readonly displayName: string } {
  let maxLv = 0;
  for (const m of mons) {
    if (m.lv > maxLv) {
      maxLv = m.lv;
    }
  }
  // Same stage cut as the rival's starter: final from Lv 36, middle from Lv 17.
  const [slug, displayName] =
    maxLv >= 36
      ? [palette.youEvolvedArtSlug, palette.youEvolvedName]
      : maxLv >= 17
        ? [palette.youMidArtSlug, palette.youMidName]
        : [palette.youArtSlug, palette.youName];
  return {
    src: getEditorialArtUrl(slug),
    alt: `Your starter ${displayName}`,
    displayName,
  };
}

function resolveStaticLeftArt(
  mons: ReadonlyArray<V2RosterMon>,
): { readonly src: string; readonly alt: string; readonly isPixel: boolean; readonly monKey: string } | undefined {
  const ace = mons.find((m) => m.isAce) ?? mons.at(-1);
  for (const mon of mons) {
    if (mon === ace) {
      continue;
    }
    const art = lookupEditorialArtByMon(mon);
    if (art) {
      return { src: getEditorialArtUrl(art.slug), alt: art.alt, isPixel: false, monKey: '' };
    }
  }
  const lead = mons.find((m) => m !== ace && m.monKey) ?? mons.find((m) => m.monKey);
  if (lead?.monKey) {
    return {
      src: MON_IMG[lead.monKey] || BLANK_GIF,
      alt: lead.name,
      isPixel: true,
      monKey: lead.monKey,
    };
  }
  return undefined;
}

function resolveOpponentArt(
  data: ExtractedRivalCard,
  mons: ReadonlyArray<V2RosterMon>,
  starter: RivalStarterChoice,
): { readonly src: string; readonly alt: string; readonly isPixel: boolean; readonly monKey: string } | null {
  const ace = mons.find((m) => m.isAce) ?? mons.at(-1);
  const aceEditorialArt = lookupEditorialArtByMon(ace);
  if (ace && aceEditorialArt) {
    return {
      src: getEditorialArtUrl(aceEditorialArt.slug),
      alt: ace.name,
      isPixel: false,
      monKey: '',
    };
  }
  if (!ace?.monKey && (data.hasStarterBranch || data.isRivalMilestone)) {
    const palette = STARTER_PALETTES[starter];
    return {
      src: getEditorialArtUrl(palette.counterArtSlug),
      alt: `${data.displayTitle}'s ${palette.counterName}`,
      isPixel: false,
      monKey: '',
    };
  }
  if (ace?.monKey) {
    return {
      src: MON_IMG[ace.monKey] || BLANK_GIF,
      alt: ace.name,
      isPixel: true,
      monKey: ace.monKey,
    };
  }
  return null;
}

function buildMatchPillHtml(
  data: ExtractedRivalCard,
  mons: ReadonlyArray<V2RosterMon>,
  starter: RivalStarterChoice,
): string {
  if (!data.starterGroup && (data.hasStarterBranch || data.isRivalMilestone)) {
    const palette = STARTER_PALETTES[starter];
    return `COUNTER: <strong>${esc(palette.counterType)} 2×</strong>`;
  }
  if (data.winCondition) {
    return esc(data.winCondition);
  }
  const topWeak = computeV2WeaknessHeat(mons, TYPES, TYPE_EFF)[0];
  if (topWeak) {
    return `WEAK TO: <strong>${esc(topWeak.typeName.toUpperCase())} ${topWeak.count}/${topWeak.total}</strong>`;
  }
  return 'SHOWDOWN: <strong>HEAD-TO-HEAD</strong>';
}

function buildRivalSubline(
  data: ExtractedRivalCard,
  mons: ReadonlyArray<V2RosterMon>,
  starter: RivalStarterChoice,
): string {
  const dualLeads = getDualLeads(data, mons);
  if (dualLeads.length >= 2) {
    return dualLeads.map((m) => (m.lv > 0 ? `${m.name.toUpperCase()} LV ${m.lv}` : m.name.toUpperCase())).join(' & ');
  }
  const ace = mons.find((m) => m.isAce) ?? mons.at(-1);
  if (ace) {
    const parts = [ace.name.toUpperCase()];
    if (ace.lv > 0) {
      parts.push(`LV ${ace.lv}`);
    }
    if (ace.ability) {
      parts.push(ace.ability.toUpperCase());
    }
    return parts.join(' · ');
  }
  if (data.hasStarterBranch || data.isRivalMilestone) {
    const palette = STARTER_PALETTES[starter];
    return `${palette.counterName.toUpperCase()} · ${palette.counterAbility.toUpperCase()}`;
  }
  return (data.subtitle || 'TACTICAL ENCOUNTER').toUpperCase();
}

function buildDuelLedgerHtml(
  data: ExtractedRivalCard,
  mons: ReadonlyArray<V2RosterMon>,
  starter: RivalStarterChoice,
): string {
  const dualLeads = getDualLeads(data, mons);
  if (dualLeads.length >= 2) {
    const allMons = getAllOpponentMons(data, starter);
    const topWeak = computeV2WeaknessHeat(allMons, TYPES, TYPE_EFF)[0];

    const leadTitle = dualLeads.map((m) => (m.lv > 0 ? `${m.name} Lv ${m.lv}` : m.name)).join(' & ');
    const leadSub =
      dualLeads
        .map((m) => {
          const typeStr = m.types.join('/');
          return typeStr ? `${m.name}: ${typeStr}` : m.name;
        })
        .join(' · ') || 'Dual Lead Slots';

    const teamNames = allMons.map((m) => m.name).join(' · ');
    const movesVal = `${allMons.length} Pokémon${teamNames ? ` · ${teamNames}` : ''}`;
    const leadMoveSnippets: Array<string> = [];
    for (const lead of dualLeads) {
      const topMoves = lead.moves.slice(0, 2).map((mv) => mv.name);
      if (topMoves.length > 0) {
        leadMoveSnippets.push(`${lead.name}: ${topMoves.join(', ')}`);
      }
    }
    const movesSub =
      leadMoveSnippets.length > 0
        ? leadMoveSnippets.join(' · ')
        : data.staticGroups.length >= 2
          ? `${data.staticGroups.length} Opponents · Multi Battle`
          : 'Double Battle Opening Pair';

    const winVal = topWeak
      ? `Target ${topWeak.typeName} (${topWeak.count}/${topWeak.total} weak)`
      : 'Focus down one side early to turn it into a 2v1';
    const winSub = data.tipText || data.bulletTexts[0] || 'Coordinate targets across both opening leads';

    return (
      '<div class="v2-dl-cell">' +
      '<div class="v2-dl-k">OPPONENT LEADS</div>' +
      `<div class="v2-dl-v">${esc(leadTitle)}</div>` +
      `<div class="v2-dl-sub">${esc(leadSub)}</div>` +
      '</div>' +
      '<div class="v2-dl-cell">' +
      '<div class="v2-dl-k">MOVESET &amp; TEAM</div>' +
      `<div class="v2-dl-v">${esc(movesVal)}</div>` +
      `<div class="v2-dl-sub">${esc(movesSub)}</div>` +
      '</div>' +
      '<div class="v2-dl-cell">' +
      '<div class="v2-dl-k">WIN CONDITION</div>' +
      `<div class="v2-dl-v">${esc(winVal)}</div>` +
      `<div class="v2-dl-sub">${esc(winSub)}</div>` +
      '</div>'
    );
  }

  const lead = mons[0];
  const ace = mons.find((m) => m.isAce) ?? mons.at(-1);
  const topWeak = computeV2WeaknessHeat(mons, TYPES, TYPE_EFF)[0];

  if (!lead) {
    const palette = STARTER_PALETTES[starter];
    const col1Val = data.subtitle || `${palette.counterName} Matchup`;
    const col1Sub = data.isRivalMilestone ? `${palette.counterType} · ${palette.counterAbility}` : 'Story Dossier';
    const col2Val = data.bulletTexts[0] || 'Check team matchups before engaging.';
    const col2Sub = data.bulletTexts[1] || 'Heals and preparation notes';
    const col3Val = data.tipText || 'Keep your party topped up before the clash.';
    const col3Sub = data.kickerLead;
    return (
      '<div class="v2-dl-cell">' +
      '<div class="v2-dl-k">ENCOUNTER BRIEF</div>' +
      `<div class="v2-dl-v">${esc(col1Val)}</div>` +
      `<div class="v2-dl-sub">${esc(col1Sub)}</div>` +
      '</div>' +
      '<div class="v2-dl-cell">' +
      '<div class="v2-dl-k">KEY INTEL</div>' +
      `<div class="v2-dl-v">${esc(col2Val)}</div>` +
      `<div class="v2-dl-sub">${esc(col2Sub)}</div>` +
      '</div>' +
      '<div class="v2-dl-cell">' +
      '<div class="v2-dl-k">WIN CONDITION</div>' +
      `<div class="v2-dl-v">${esc(col3Val)}</div>` +
      `<div class="v2-dl-sub">${esc(col3Sub)}</div>` +
      '</div>'
    );
  }

  const leadTitle = lead.lv > 0 ? `${lead.name} · Lv ${lead.lv}` : lead.name;
  const leadMetaParts: Array<string> = [];
  if (lead.types.length > 0) {
    leadMetaParts.push(lead.types.join('/'));
  }
  if (lead.ability) {
    leadMetaParts.push(lead.ability);
  }
  if (lead.item) {
    leadMetaParts.push(lead.item);
  }
  const leadSub = leadMetaParts.join(' · ') || 'Lead Slot';

  const moveStrs = lead.moves.slice(0, 3).map((mv) => {
    const pw = formatMovePower(mv.power);
    return pw !== '-' ? `${mv.name} (${pw})` : mv.name;
  });
  const movesVal = moveStrs.join(' · ') || 'Standard Moveset';
  const teamNames = mons.map((m) => m.name).join(' · ');
  const movesSub = mons.length > 1 ? `Team: ${teamNames}` : ace?.item ? `Held: ${ace.item}` : 'Single Pokémon';

  let winVal: string;
  if (data.winCondition) {
    winVal = data.winCondition;
  } else if (topWeak) {
    winVal = `Target ${topWeak.typeName} (${topWeak.count}/${topWeak.total} weak)`;
  } else if (ace) {
    winVal = `Prepare an answer for ${ace.name} (Lv ${ace.lv})`;
  } else {
    winVal = 'Maintain HP tempo and pivot on resistances';
  }
  const winSub =
    data.tipText ||
    data.bulletTexts[0] ||
    (ace && ace.stats[5]?.value ? `Ace Speed benchmark: ${ace.stats[5].value} Spe` : 'Watch switch tempo');

  return (
    '<div class="v2-dl-cell">' +
    '<div class="v2-dl-k">OPPONENT LEAD</div>' +
    `<div class="v2-dl-v">${esc(leadTitle)}</div>` +
    `<div class="v2-dl-sub">${esc(leadSub)}</div>` +
    '</div>' +
    '<div class="v2-dl-cell">' +
    '<div class="v2-dl-k">MOVESET &amp; TEAM</div>' +
    `<div class="v2-dl-v">${esc(movesVal)}</div>` +
    `<div class="v2-dl-sub">${esc(movesSub)}</div>` +
    '</div>' +
    '<div class="v2-dl-cell">' +
    '<div class="v2-dl-k">WIN CONDITION</div>' +
    `<div class="v2-dl-v">${esc(winVal)}</div>` +
    `<div class="v2-dl-sub">${esc(winSub)}</div>` +
    '</div>'
  );
}

function setRivalRosterExpanded(wrap: HTMLElement, isOpen: boolean): void {
  wrap.dataset['open'] = isOpen ? 'true' : 'false';
  const toggleBtn = wrap.querySelector<HTMLElement>('[data-v2-rival-roster-toggle]');
  if (toggleBtn) {
    toggleBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    toggleBtn.classList.toggle('border-b', isOpen);
    toggleBtn.classList.toggle('border-border', isOpen);
    toggleBtn.classList.toggle('text-foreground', isOpen);
  }
  const chev = wrap.querySelector<HTMLElement>('.v2-rival-chev');
  if (chev) {
    chev.classList.toggle('rotate-90', isOpen);
    chev.classList.toggle('text-foreground', isOpen);
  }
  const panel = wrap.querySelector<HTMLElement>('[data-v2-rival-roster-panel]');
  if (panel) {
    panel.style.gridTemplateRows = isOpen ? '1fr' : '0fr';
    panel.style.opacity = isOpen ? '1' : '0';
    panel.setAttribute('aria-hidden', isOpen ? 'false' : 'true');
    panel.inert = !isOpen;
    if (!isOpen) {
      const closing = panel.getAnimations().map((animation) => animation.finished);
      void Promise.allSettled(closing).then(() => {
        if (panel.inert && panel.isConnected) {
          releaseRosters(panel);
        }
      });
    }
  }
}

function populateRivalRosters(root: HTMLElement, data: ExtractedRivalCard, mons: readonly V2RosterMon[]) {
  const groups = !data.hasStarterBranch && data.staticGroups.length > 1 ? data.staticGroups : [{ mons }];
  root
    .querySelectorAll<HTMLElement>('[data-rival-team]')
    .forEach((target, i) => mountRoster(target, groups[i]?.mons ?? []));
}

function buildExpandableRosterHtml(data: ExtractedRivalCard, mons: ReadonlyArray<V2RosterMon>, isOpen = false): string {
  let summaryLabel: string;
  let bodyHtml: string;

  if (!data.hasStarterBranch && data.staticGroups.length > 1) {
    const totalMons = data.staticGroups.reduce((sum, g) => sum + g.mons.length, 0);
    summaryLabel = `FULL TACTICAL ROSTERS · ${data.staticGroups.length} BATTLES · ${totalMons} POKÉMON`;
    bodyHtml = data.staticGroups
      .map((g) => {
        const dossier = g.tid ? dossierButton(g.tid) : '';
        return (
          '<div class="v2-roster-bar">' +
          `<span>${esc(g.label.toUpperCase())}</span>` +
          (dossier ? `<span class="v2-roster-acts">${dossier}</span>` : '') +
          '</div>' +
          '<div class="contents" data-rival-team></div>'
        );
      })
      .join('');
  } else if (mons.length > 1) {
    summaryLabel = `FULL TACTICAL ROSTER · ${mons.length} POKÉMON`;
    bodyHtml = '<div class="contents" data-rival-team></div>';
  } else {
    return '';
  }

  const openRows = isOpen ? '1fr' : '0fr';
  const openOpacity = isOpen ? '1' : '0';
  const btnOpenCls = isOpen ? ' border-b border-border text-foreground' : '';
  const chevOpenCls = isOpen ? ' rotate-90 text-foreground' : '';
  const inertAttr = isOpen ? '' : ' inert';

  return (
    `<div class="v2-rival-roster-wrap border-t border-border bg-background overflow-hidden" data-v2-rival-roster="1" data-open="${isOpen}">` +
    `<button type="button" class="v2-rival-roster-toggle v2-rival-roster-sum appearance-none w-full border-0 text-left${btnOpenCls}" data-v2-rival-roster-toggle="1" aria-expanded="${isOpen}">` +
    `<span class="v2-rival-roster-l"><span class="v2-rival-chev ui-ic icon-[lucide--chevron-right] size-3.5 shrink-0 inline-block transition-transform duration-200 ease-out${chevOpenCls}" aria-hidden="true"></span><span>${esc(summaryLabel)}</span></span>` +
    '<span class="v2-rival-roster-r">STATS &amp; MOVES</span>' +
    '</button>' +
    `<div class="v2-rival-roster-panel grid transition-[grid-template-rows,opacity] duration-200 ease-out motion-reduce:transition-none" data-v2-rival-roster-panel="1" style="grid-template-rows:${openRows};opacity:${openOpacity}" aria-hidden="${!isOpen}"${inertAttr}>` +
    '<div class="overflow-hidden min-h-0">' +
    `<div class="v2-rival-roster-body">${bodyHtml}</div>` +
    '</div>' +
    '</div>' +
    '</div>'
  );
}

function getOpponentArtClasses(isPixel: boolean): string {
  return isPixel ? 'v2-counter-art ed-pixel-sprite [image-rendering:pixelated]' : 'v2-counter-art';
}

function syncTagAllyLeadDom(
  card: HTMLElement,
  data: ExtractedRivalCard,
  chosenStarter: RivalStarterChoice | null,
): void {
  const allyLead = resolveTagAllyLead(data, chosenStarter);
  if (!allyLead) {
    return;
  }
  const allyLeadSub = card.querySelector<HTMLElement>('[data-v2-ally-lead-sub]');
  if (allyLeadSub) {
    allyLeadSub.textContent = allyLead.subline;
  }
  const allyLeadImg = card.querySelector<HTMLImageElement>('[data-v2-ally-lead-img]');
  if (allyLeadImg) {
    allyLeadImg.src = allyLead.src;
    allyLeadImg.alt = allyLead.alt;
    allyLeadImg.className = getTagAllyLeadImgClasses(allyLead.isPixel);
    if (allyLead.isPixel && allyLead.monKey) {
      allyLeadImg.dataset['mon'] = allyLead.monKey;
    } else {
      delete allyLeadImg.dataset['mon'];
    }
  }
}

interface DossierLedgerCell {
  readonly kicker: string;
  readonly sub: string;
  readonly body: string;
  readonly isOutlook: boolean;
}

function parseDossierBulletCell(raw: string): DossierLedgerCell {
  const colonIdx = raw.indexOf(':');
  if (colonIdx > 0 && colonIdx < 96) {
    const headRaw = raw.slice(0, colonIdx).trim();
    const body = raw.slice(colonIdx + 1).trim();
    const parenMatch = /^([^(]+?)\s*\(([^)]+)\)\s*$/.exec(headRaw);
    if (parenMatch?.[1] && parenMatch[2]) {
      return {
        kicker: parenMatch[1].trim().toUpperCase(),
        sub: parenMatch[2].trim(),
        body,
        isOutlook: false,
      };
    }
    return {
      kicker: headRaw.toUpperCase(),
      sub: '',
      body,
      isOutlook: false,
    };
  }
  return {
    kicker: 'KEY INTEL',
    sub: '',
    body: raw,
    isOutlook: false,
  };
}

function buildStoryDossierVisualHtml(data: ExtractedRivalCard): string {
  const isPlasmaDossier = data.isPlasmaGruntsOpponent || /\bteam\s+plasma\b/i.test(data.rawTitle);
  if (isPlasmaDossier) {
    const hasPlasmaM = Object.hasOwn(TRAINER_PORTRAIT_ART, 'plasma-grunt-m');
    const hasPlasmaF = Object.hasOwn(TRAINER_PORTRAIT_ART, 'plasma-grunt-f');
    if (hasPlasmaM && hasPlasmaF) {
      const entryM = TRAINER_PORTRAIT_ART['plasma-grunt-m'];
      const entryF = TRAINER_PORTRAIT_ART['plasma-grunt-f'];
      return (
        '<div class="relative z-2 flex items-end justify-center -space-x-6">' +
        `<img class="h-[224px] sm:h-[235px] w-auto object-contain object-bottom drop-shadow-[0_14px_22px_rgba(0,0,0,0.65)] pointer-events-none select-none" src="${esc(getTrainerArtUrl('plasma-grunt-m'))}" alt="${esc(entryM?.name || 'Team Plasma Grunt')}" width="${entryM?.width ?? 160}" height="${entryM?.height ?? 320}" loading="lazy" decoding="async" onerror="this.hidden=true">` +
        `<img class="h-[224px] sm:h-[235px] w-auto object-contain object-bottom relative z-1 drop-shadow-[0_14px_22px_rgba(0,0,0,0.65)] pointer-events-none select-none" src="${esc(getTrainerArtUrl('plasma-grunt-f'))}" alt="${esc(entryF?.name || 'Team Plasma Grunt')}" width="${entryF?.width ?? 160}" height="${entryF?.height ?? 320}" loading="lazy" decoding="async" onerror="this.hidden=true">` +
        '</div>'
      );
    }
    if (hasPlasmaM) {
      const entryM = TRAINER_PORTRAIT_ART['plasma-grunt-m'];
      return `<img class="relative z-2 h-[224px] sm:h-[235px] w-auto object-contain object-bottom drop-shadow-[0_14px_22px_rgba(0,0,0,0.65)] pointer-events-none select-none" src="${esc(getTrainerArtUrl('plasma-grunt-m'))}" alt="${esc(entryM?.name || 'Team Plasma Grunt')}" width="${entryM?.width ?? 160}" height="${entryM?.height ?? 320}" loading="lazy" decoding="async" onerror="this.hidden=true">`;
    }
  }
  if (data.trainerSlugs.length >= 2) {
    const slugA = data.trainerSlugs[0] || '';
    const slugB = data.trainerSlugs[1] || '';
    const entryA = TRAINER_PORTRAIT_ART[slugA];
    const entryB = TRAINER_PORTRAIT_ART[slugB];
    return (
      '<div class="relative z-2 flex items-end justify-center -space-x-6">' +
      `<img class="h-[212px] sm:h-[228px] w-auto object-contain object-bottom drop-shadow-[0_14px_22px_rgba(0,0,0,0.6)] pointer-events-none select-none" src="${esc(getTrainerArtUrl(slugB))}" alt="${esc(entryB?.name || data.displayTitle)}" width="${entryB?.width ?? 140}" height="${entryB?.height ?? 280}" loading="lazy" decoding="async" onerror="this.hidden=true">` +
      `<img class="h-[220px] sm:h-[235px] w-auto object-contain object-bottom relative z-1 drop-shadow-[0_14px_22px_rgba(0,0,0,0.6)] pointer-events-none select-none" src="${esc(getTrainerArtUrl(slugA))}" alt="${esc(entryA?.name || data.displayTitle)}" width="${entryA?.width ?? 140}" height="${entryA?.height ?? 280}" loading="lazy" decoding="async" onerror="this.hidden=true">` +
      '</div>'
    );
  }
  if (data.trainerSlugs[0]) {
    const slug = data.trainerSlugs[0];
    const entry = TRAINER_PORTRAIT_ART[slug];
    return `<img class="relative z-2 h-[220px] sm:h-[235px] w-auto object-contain object-bottom drop-shadow-[0_14px_22px_rgba(0,0,0,0.6)] pointer-events-none select-none" src="${esc(getTrainerArtUrl(slug))}" alt="${esc(entry?.name || data.displayTitle)}" width="${entry?.width ?? 160}" height="${entry?.height ?? 320}" loading="lazy" decoding="async" onerror="this.hidden=true">`;
  }
  if (data.fallbackPortraits.length > 0) {
    const imgs = data.fallbackPortraits
      .slice(0, 2)
      .map(
        (p) =>
          `<img class="ed-pixel-sprite w-[144px] h-[144px] sm:w-[156px] sm:h-[156px] object-contain object-bottom [image-rendering:pixelated] drop-shadow-[0_14px_20px_rgba(0,0,0,0.65)] pointer-events-none select-none shrink-0" src="${esc(p.src)}" alt="${esc(p.alt)}" width="156" height="156" loading="lazy" decoding="async">`,
      )
      .join('');
    return `<div class="relative z-2 flex items-end justify-center -space-x-4">${imgs}</div>`;
  }
  return '';
}

function buildStoryDossierPlateHtml(data: ExtractedRivalCard): string {
  const headerKicker = data.kickerLead === 'RIVAL SHOWDOWN' ? 'FACTION DOSSIER' : data.kickerLead;
  const headerSub = data.kickerSub || (data.subtitle ? `· ${data.subtitle.toUpperCase()}` : '');
  const showDistinctSub = Boolean(data.subtitle && data.subtitle.toLowerCase() !== data.displayTitle.toLowerCase());
  const subtitleHtml = showDistinctSub
    ? `<div class="text-[13px] font-semibold text-muted-foreground leading-snug">${esc(data.subtitle)}</div>`
    : '';
  const visualHtml = buildStoryDossierVisualHtml(data);

  const cells: Array<DossierLedgerCell> = [];
  for (const bullet of data.bulletTexts) {
    cells.push(parseDossierBulletCell(bullet));
  }
  if (data.tipText) {
    cells.push({
      kicker: 'TACTICAL OUTLOOK',
      sub: '',
      body: data.tipText,
      isOutlook: true,
    });
  }

  let ledgerHtml = '';
  if (cells.length > 0) {
    const gridColsCls =
      cells.length === 1
        ? 'grid-cols-1'
        : cells.length === 2 || cells.length === 4
          ? 'grid-cols-1 md:grid-cols-2'
          : 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3';
    const cellsHtml = cells
      .map((cell) => {
        const kickerCls = cell.isOutlook
          ? 'font-mono text-[9px] font-bold tracking-[0.12em] uppercase text-foreground'
          : 'font-mono text-[9px] font-bold tracking-[0.12em] uppercase text-milestone-fg';
        const subHtml = cell.sub
          ? `<div class="font-mono text-[9.5px] font-medium text-muted-foreground leading-snug">${esc(cell.sub)}</div>`
          : '';
        return (
          '<div class="bg-card p-4 flex flex-col gap-1.5 min-w-0">' +
          `<div class="${kickerCls}">${esc(cell.kicker)}</div>` +
          subHtml +
          `<p class="m-0 text-[12px] leading-[1.55] [color:var(--body-ink)]">${esc(cell.body)}</p>` +
          '</div>'
        );
      })
      .join('');
    ledgerHtml = `<footer class="v2-faction-ledger grid ${gridColsCls} gap-px bg-[var(--border)]">${cellsHtml}</footer>`;
  }

  const featureBorderCls = ledgerHtml ? 'border-b border-border ' : '';

  return (
    battleHeader(data.displayTitle, headerKicker, headerSub, '', 'rival') +
    `<section class="v2-faction-feature grid grid-cols-1 md:grid-cols-[minmax(0,1.45fr)_minmax(240px,0.65fr)] ${featureBorderCls}bg-card">` +
    '<div class="p-5 flex flex-col gap-3 min-w-0">' +
    `<span class="font-mono text-[9.5px] font-bold tracking-[0.14em] uppercase text-milestone-fg">${esc(headerKicker)}</span>` +
    '<div class="flex flex-col gap-1 min-w-0">' +
    `<h2 class="m-0 font-display text-[26px] font-extrabold tracking-[-0.025em] leading-[1.08] text-foreground">${esc(data.displayTitle)}</h2>` +
    subtitleHtml +
    '</div>' +
    `<p class="m-0 text-[13px] leading-[1.6] [color:var(--body-ink)] max-w-[64ch]">${data.storyHtml}</p>` +
    '</div>' +
    '<div class="relative overflow-hidden [background:radial-gradient(ellipse_at_50%_58%,_color-mix(in_oklch,_var(--crimson)_14%,_var(--card))_0%,_var(--background)_72%)] md:border-l border-t md:border-t-0 border-border flex flex-col items-center justify-end px-4 pt-5 pb-2 min-h-[220px]">' +
    visualHtml +
    '</div>' +
    '</section>' +
    ledgerHtml +
    data.playbookHtml
  );
}

export function syncRivalStarterV2(card: HTMLElement, starter: RivalStarterChoice | 'none', group?: string): void {
  if (card.dataset['v2Dossier'] === '1') {
    return;
  }
  const data = rivalCardStore.get(card);
  if (!data || data.starterGroup !== group) {
    return;
  }
  const hasStarterSwitch = data.hasStarterBranch || data.isRivalMilestone;
  if (starter === 'none') {
    card.dataset['starter'] = starter;
    card.dataset['v2Starter'] = starter;
    if (hasStarterSwitch) {
      setStarterGateLocked(card, true);
    }
    syncTagAllyLeadDom(card, data, null);
    return;
  }

  if (hasStarterSwitch) {
    setStarterGateLocked(card, false);
  }
  syncTagAllyLeadDom(card, data, starter);

  const palette = playerPalette(data, starter);
  const mons = getMonsForStarter(data, starter);
  const allMons = getAllOpponentMons(data, starter);
  const tid = getTidForStarter(data, starter);
  const oppArt = resolveOpponentArt(data, mons, starter);
  const youArt = resolvePlayerStarterArt(palette, mons);

  card.dataset['starter'] = starter;
  card.dataset['v2Starter'] = starter;

  syncStarterSwitch(card, starter);

  const dossierBtn = card.querySelector<HTMLElement>('.v2-dossier-btn[data-trainer-link]');
  if (dossierBtn && tid) {
    dossierBtn.dataset['trainerLink'] = tid;
  }

  const cornerTag = card.querySelector<HTMLElement>('.v2-corner-tag');
  if (cornerTag && (data.hasStarterBranch || data.isRivalMilestone)) {
    cornerTag.textContent = `YOUR PICK · ${palette.youType}`;
  }

  const youTitle = card.querySelector<HTMLElement>('.v2-you-title');
  if (youTitle && (data.hasStarterBranch || data.isRivalMilestone)) {
    youTitle.textContent = youArt.displayName;
  }

  const youImg = card.querySelector<HTMLImageElement>('.v2-mon-cut');
  if (youImg && (data.hasStarterBranch || data.isRivalMilestone)) {
    youImg.src = youArt.src;
    youImg.alt = youArt.alt;
  }

  const matchPill = card.querySelector<HTMLElement>('.v2-match-pill');
  if (matchPill) {
    matchPill.innerHTML = buildMatchPillHtml(data, allMons, starter);
  }

  const rivalKicker = card.querySelector<HTMLElement>('.v2-rival-kicker');
  if (rivalKicker) {
    rivalKicker.textContent =
      allMons.length > 0
        ? `${data.isTagBattle ? 'OPPONENT CORNER' : 'RIVAL CORNER'} · ${allMons.length} POKÉMON`
        : 'FACTION DOSSIER · STORY CLASH';
  }

  const rivalSub = card.querySelector<HTMLElement>('.v2-corner-rival .v2-rival-sub');
  if (rivalSub) {
    rivalSub.textContent = buildRivalSubline(data, mons, starter);
  }

  const oppImg = card.querySelector<HTMLImageElement>('.v2-counter-art');
  if (oppImg) {
    if (oppArt) {
      oppImg.hidden = false;
      oppImg.src = oppArt.src;
      oppImg.alt = oppArt.alt;
      oppImg.className = getOpponentArtClasses(oppArt.isPixel);
      if (oppArt.isPixel && oppArt.monKey) {
        oppImg.dataset['mon'] = oppArt.monKey;
      } else {
        delete oppImg.dataset['mon'];
      }
    } else {
      oppImg.hidden = true;
    }
  }

  updateRivalRoster(card, data, starter);
}

export function refreshRivalSpreadV2(card: HTMLElement, ctx: EditorialHydrationContext): void {
  const data = rivalCardStore.get(card);
  if (!data || data.starterGroup || card.dataset['v2Dossier'] === '1' || !ctx.dataReady) {
    return;
  }

  const hydrate = (branch: RivalBranchData) => ({
    tid: branch.tid,
    mons: resolveRosterFromContext(branch.tid, ctx.activeDiff, ctx, branch.mons),
  });
  const staticGroups = data.staticGroups.map((group) => ({ ...group, ...hydrate(group) }));
  const updated = {
    ...data,
    staticGroups,
    staticMons:
      staticGroups[0]?.mons ??
      (data.hasStarterBranch
        ? data.staticMons
        : resolveRosterFromContext(data.defaultTid, ctx.activeDiff, ctx, data.staticMons)),
    branches: data.hasStarterBranch
      ? {
          snivy: hydrate(data.branches.snivy),
          tepig: hydrate(data.branches.tepig),
          oshawott: hydrate(data.branches.oshawott),
        }
      : data.branches,
  };
  rivalCardStore.set(card, updated);
  const starter = card.dataset['v2Starter'];
  if (isStarterChoice(starter)) {
    syncRivalStarterV2(card, starter);
  } else {
    updateRivalRoster(card, updated, 'tepig');
  }
}

function updateRivalRoster(card: HTMLElement, data: ExtractedRivalCard, starter: RivalStarterChoice): void {
  const mons = getMonsForStarter(data, starter);
  const ledger = card.querySelector<HTMLElement>('.v2-duel-ledger');
  if (ledger) {
    ledger.innerHTML = buildDuelLedgerHtml(data, mons, starter);
  }

  const advice = card.querySelector<HTMLElement>('[data-roster-advice]');
  if (advice) {
    advice.innerHTML = usesAspertia()
      ? rosterPlaybook(getAllOpponentMons(data, starter), data.cardId)
      : data.playbookHtml;
  }
  const rosterSlot = card.querySelector<HTMLElement>('[data-v2-rival-roster-slot]');
  if (rosterSlot) {
    const existingWrap = rosterSlot.querySelector<HTMLElement>('[data-v2-rival-roster]');
    const wasOpen = existingWrap?.dataset['open'] === 'true';
    releaseRosters(rosterSlot);
    rosterSlot.innerHTML = buildExpandableRosterHtml(data, mons, wasOpen);
    if (wasOpen) {
      populateRivalRosters(rosterSlot, data, mons);
    }
  }
}

export function upgradeRivalSpreadV2(card: HTMLElement, ctx?: EditorialHydrationContext): void {
  if (card.dataset['edV2Rival'] === '1') {
    const chosen = resolveChosenStarter(ctx);
    syncRivalStarterV2(card, chosen ?? 'none');
    return;
  }

  const data = extractRivalCardData(card, ctx);
  renderRivalSpreadV2(card, data, ctx);
}

export function renderRivalSpreadV2(
  card: HTMLElement,
  data: ExtractedRivalCard,
  ctx?: EditorialHydrationContext,
): void {
  rivalCardStore.set(card, data);

  const chosenStarter = resolveChosenStarter(ctx);
  const starter = chosenStarter ?? 'tepig';
  const palette = playerPalette(data, starter);
  const mons = getMonsForStarter(data, starter);
  const allMons = getAllOpponentMons(data, starter);
  const tid = getTidForStarter(data, starter);
  const oppArt = resolveOpponentArt(data, mons, starter);
  const youArt = resolvePlayerStarterArt(palette, mons);
  const dualLeads = getDualLeads(data, mons);

  const trackerLabel = card.querySelector<HTMLLabelElement>('label.trk-pill-lbl');
  const hasStarterSwitch = data.hasStarterBranch || data.isRivalMilestone;
  const isStoryDossier = !hasStarterSwitch && mons.length === 0 && data.staticGroups.length === 0;

  if (isStoryDossier) {
    if (trackerLabel) {
      upgradeTrackerActionPill(trackerLabel, 'Done');
    }
    const doc = card.ownerDocument;
    const wrapper = doc.createElement('div');
    wrapper.className = 'v2-rival-shell';
    wrapper.innerHTML = buildStoryDossierPlateHtml(data);
    if (trackerLabel) {
      const ctrls = wrapper.querySelector('.v2-rv-ctrls');
      if (ctrls) {
        ctrls.append(trackerLabel);
      }
    }
    card.replaceChildren();
    while (wrapper.firstChild) {
      card.append(wrapper.firstChild);
    }
    card.style.removeProperty('border-color');
    card.classList.add('v2-rival', 'ed-grain');
    card.dataset['edV2Rival'] = '1';
    card.dataset['v2Dossier'] = '1';
    return;
  }

  if (trackerLabel) {
    upgradeTrackerActionPill(trackerLabel, 'Defeated');
  }
  let trainerArtHtml = '';
  let isDuoTrainer = false;
  if (data.isPlasmaGruntsOpponent) {
    isDuoTrainer = data.staticGroups.length >= 2;
    trainerArtHtml = buildPlasmaGruntsArtHtml(isDuoTrainer);
  } else if (data.trainerSlugs.length >= 2) {
    isDuoTrainer = true;
    const slugA = data.trainerSlugs[0] || '';
    const slugB = data.trainerSlugs[1] || '';
    const entryA = TRAINER_PORTRAIT_ART[slugA];
    const entryB = TRAINER_PORTRAIT_ART[slugB];
    trainerArtHtml =
      `<img class="v2-hugh-art is-duo-secondary" src="${esc(getTrainerArtUrl(slugB))}" alt="${esc(entryB?.name || data.displayTitle)}" width="${entryB?.width ?? 180}" height="${entryB?.height ?? 360}" loading="lazy" decoding="async" onerror="this.hidden=true">` +
      `<img class="v2-hugh-art is-duo-primary" src="${esc(getTrainerArtUrl(slugA))}" alt="${esc(entryA?.name || data.displayTitle)}" width="${entryA?.width ?? 180}" height="${entryA?.height ?? 360}" loading="lazy" decoding="async" onerror="this.hidden=true">`;
  } else if (data.trainerSlugs[0]) {
    const slug = data.trainerSlugs[0];
    const trainerEntry = TRAINER_PORTRAIT_ART[slug];
    trainerArtHtml = `<img class="v2-hugh-art" src="${esc(getTrainerArtUrl(slug))}" alt="${esc(data.displayTitle)}" width="${trainerEntry?.width ?? 180}" height="${trainerEntry?.height ?? 360}" loading="lazy" decoding="async" onerror="this.hidden=true">`;
  } else if (data.fallbackPortraitSrc) {
    trainerArtHtml = `<img class="v2-hugh-art ed-pixel-sprite is-sprite-fallback" src="${esc(data.fallbackPortraitSrc)}" alt="${esc(data.displayTitle)}" width="96" height="96" loading="lazy" decoding="async">`;
  }

  const oppImgHtml =
    dualLeads.length >= 2
      ? buildTagOpponentLeadsHtml(dualLeads)
      : oppArt
        ? `<img class="${getOpponentArtClasses(oppArt.isPixel)}" src="${esc(oppArt.src)}"${oppArt.isPixel && oppArt.monKey ? ` data-mon="${esc(oppArt.monKey)}"` : ''} alt="${esc(oppArt.alt)}" width="144" height="144" loading="lazy" decoding="async">`
        : '';

  const rivalKickerText =
    allMons.length > 0
      ? `${data.isTagBattle ? 'OPPONENT CORNER' : 'RIVAL CORNER'} · ${allMons.length} POKÉMON`
      : 'FACTION DOSSIER · STORY CLASH';

  const starterSegHtml = hasStarterSwitch ? starterSwitch(starter, false, data.starterGroup) : '';

  const dossierBtnHtml = tid ? dossierButton(tid) : '';

  const tagAllyLead = !hasStarterSwitch ? resolveTagAllyLead(data, chosenStarter) : null;
  let staticLeftArtHtml = '';
  if (!hasStarterSwitch) {
    if (data.isTagBattle && data.allyTrainerSlug) {
      const allyEntry = TRAINER_PORTRAIT_ART[data.allyTrainerSlug];
      const allyPortraitHtml = `<img class="v2-tag-ally-art" src="${esc(getTrainerArtUrl(data.allyTrainerSlug))}" alt="${esc(allyEntry?.name || data.allyTitle)}" width="${allyEntry?.width ?? 150}" height="${allyEntry?.height ?? 210}" loading="lazy" decoding="async" onerror="this.hidden=true">`;
      if (tagAllyLead) {
        const monAttr = tagAllyLead.isPixel && tagAllyLead.monKey ? ` data-mon="${esc(tagAllyLead.monKey)}"` : '';
        const allyLeadHtml = `<img class="${getTagAllyLeadImgClasses(tagAllyLead.isPixel)}" src="${esc(tagAllyLead.src)}"${monAttr} data-v2-ally-lead-img="1" alt="${esc(tagAllyLead.alt)}" width="116" height="116" loading="lazy" decoding="async">`;
        staticLeftArtHtml = `<div class="v2-tag-ally-pair">${allyPortraitHtml}${allyLeadHtml}</div>`;
      } else {
        staticLeftArtHtml = allyPortraitHtml;
      }
    } else if (data.isTagBattle && data.allyFallbackPortraitSrc) {
      staticLeftArtHtml = `<img class="v2-tag-ally-art ed-pixel-sprite is-sprite-fallback" src="${esc(data.allyFallbackPortraitSrc)}" alt="${esc(data.allyTitle)}" width="96" height="96" loading="lazy" decoding="async">`;
    } else {
      const staticLeftArt = resolveStaticLeftArt(mons);
      if (staticLeftArt) {
        if (staticLeftArt.isPixel && staticLeftArt.monKey) {
          staticLeftArtHtml = `<img class="v2-mon-cut ed-pixel-sprite" src="${esc(staticLeftArt.src)}" data-mon="${esc(staticLeftArt.monKey)}" alt="${esc(staticLeftArt.alt)}" width="96" height="96" loading="lazy" decoding="async" onerror="this.hidden=true">`;
        } else {
          staticLeftArtHtml = `<img class="v2-mon-cut" src="${esc(staticLeftArt.src)}" alt="${esc(staticLeftArt.alt)}" width="116" height="116" loading="lazy" decoding="async" onerror="this.hidden=true">`;
        }
      }
    }
  }

  const leftDossierTag = data.isTagBattle ? 'YOUR CORNER · TAG PARTNER' : data.kickerLead;
  const leftDossierTitle = data.isTagBattle && data.allyTitle ? data.allyTitle : data.subtitle || data.displayTitle;
  const tagAllySublineHtml = tagAllyLead
    ? `<div class="v2-ally-sub [font-family:var(--font-mono)] text-[10px] text-muted-foreground mb-1.5" data-v2-ally-lead-sub="1">${esc(tagAllyLead.subline)}</div>`
    : '';

  const tagCornerCls = data.isTagBattle ? ' is-tag-corner' : '';
  const storyCopyHtml = data.storyHtml ? `<p class="v2-you-copy max-w-[36ch]">${data.storyHtml}</p>` : '';
  const leftCornerHtml = hasStarterSwitch
    ? '<div class="v2-corner-you justify-start gap-3">' +
      '<div class="v2-you-head">' +
      `<span class="v2-corner-tag">YOUR PICK · ${esc(palette.youType)}</span>` +
      `<h2 class="v2-you-title">${esc(youArt.displayName)}</h2>` +
      '</div>' +
      storyCopyHtml +
      '<div class="v2-you-mon-row">' +
      `<img class="v2-mon-cut" src="${esc(youArt.src)}" alt="${esc(youArt.alt)}" width="116" height="116" loading="lazy" decoding="async">` +
      '</div>' +
      '</div>'
    : `<div class="v2-corner-you is-dossier${tagCornerCls} justify-start gap-3">` +
      '<div class="v2-you-head">' +
      `<span class="v2-corner-tag">${esc(leftDossierTag)}</span>` +
      `<h2 class="v2-you-title">${esc(leftDossierTitle)}</h2>` +
      tagAllySublineHtml +
      '</div>' +
      storyCopyHtml +
      '<div class="v2-you-mon-row">' +
      staticLeftArtHtml +
      '</div>' +
      '</div>';

  const isStarterLocked = hasStarterSwitch && chosenStarter === null;
  const stageBodyCls = isStarterLocked
    ? 'v2-rival-stage-body col-start-1 row-start-1 min-w-0 flex flex-col invisible pointer-events-none select-none'
    : 'v2-rival-stage-body col-start-1 row-start-1 min-w-0 flex flex-col';
  const stageBodyAria = isStarterLocked ? ' aria-hidden="true"' : '';
  const starterGateHtml = hasStarterSwitch ? buildStarterPickerGateHtml(data) : '';

  const doc = card.ownerDocument;
  const wrapper = doc.createElement('div');
  wrapper.className = 'v2-rival-shell';
  wrapper.innerHTML =
    battleHeader(data.displayTitle, data.kickerLead, data.kickerSub, starterSegHtml + dossierBtnHtml, 'rival') +
    '<div class="v2-rival-stack grid grid-cols-1 relative">' +
    `<div class="${stageBodyCls}" data-v2-rival-stage-body="1"${stageBodyAria}>` +
    '<section class="v2-arena">' +
    '<div class="v2-arena-left-bg" aria-hidden="true"></div>' +
    '<div class="v2-arena-right-slash" aria-hidden="true"></div>' +
    '<div class="v2-arena-speedlines" aria-hidden="true"></div>' +
    '<div class="v2-arena-seam" aria-hidden="true"></div>' +
    `<div class="v2-hugh-bleed" aria-hidden="true">${esc(data.bleedWord)}</div>` +
    '<div class="v2-vs-mark" aria-hidden="true">VS</div>' +
    leftCornerHtml +
    '<div class="v2-corner-rival">' +
    '<div class="v2-rival-head">' +
    '<div class="v2-rival-head-top">' +
    `<span class="v2-rival-kicker">${esc(rivalKickerText)}</span>` +
    `<div class="v2-match-pill">${buildMatchPillHtml(data, allMons, starter)}</div>` +
    '</div>' +
    `<h2 class="v2-rival-title">${esc(data.displayTitle)}</h2>` +
    `<div class="v2-rival-sub">${esc(buildRivalSubline(data, mons, starter))}</div>` +
    '</div>' +
    '<div class="v2-rival-duo">' +
    (oppImgHtml ? `<div class="v2-rv-mons${dualLeads.length >= 2 ? ' is-dual' : ''}">${oppImgHtml}</div>` : '') +
    (trainerArtHtml ? `<div class="v2-rv-trainers${isDuoTrainer ? ' is-duo' : ''}">${trainerArtHtml}</div>` : '') +
    '</div>' +
    '</div>' +
    '</section>' +
    `<footer class="v2-duel-ledger">${buildDuelLedgerHtml(data, mons, starter)}</footer>` +
    `<div data-v2-rival-roster-slot="1">${buildExpandableRosterHtml(data, mons)}</div>` +
    (data.playbookHtml && !data.starterGroup
      ? `<div data-roster-advice>${usesAspertia() ? rosterPlaybook(allMons, data.cardId) : data.playbookHtml}</div>`
      : data.playbookHtml) +
    '</div>' +
    starterGateHtml +
    '</div>';

  if (trackerLabel) {
    const ctrls = wrapper.querySelector('.v2-rv-ctrls');
    if (ctrls) {
      ctrls.append(trackerLabel);
    }
  }

  releaseRosters(card);
  card.replaceChildren();
  while (wrapper.firstChild) {
    card.append(wrapper.firstChild);
  }

  // Clear inline red gradient border from legacy sd-card so V2 obsidian framing owns the card.
  card.style.removeProperty('border-color');
  card.classList.add('v2-rival', 'ed-grain');
  card.dataset['edV2Rival'] = '1';
  card.dataset['starter'] = chosenStarter ?? 'none';
  card.dataset['v2Starter'] = chosenStarter ?? 'none';
  if (hasStarterSwitch) {
    setStarterGateLocked(card, isStarterLocked);
  }

  card.addEventListener('click', (ev) => {
    if (!isElement(ev.target)) {
      return;
    }
    const rosterToggle = ev.target.closest<HTMLElement>('[data-v2-rival-roster-toggle]');
    if (rosterToggle) {
      const rosterWrap = rosterToggle.closest<HTMLElement>('[data-v2-rival-roster]');
      if (rosterWrap) {
        ev.stopPropagation();
        const isCurrentlyOpen = rosterWrap.dataset['open'] === 'true';
        if (!isCurrentlyOpen && !rosterWrap.querySelector('[data-rival-team] > *')) {
          const current = rivalCardStore.get(card) ?? data;
          const choice = card.dataset['v2Starter'];
          populateRivalRosters(
            rosterWrap,
            current,
            getMonsForStarter(current, isStarterChoice(choice) ? choice : 'tepig'),
          );
        }
        setRivalRosterExpanded(rosterWrap, !isCurrentlyOpen);
      }
      return;
    }
    const stBtn = ev.target.closest<HTMLElement>('.v2-st-seg [data-st], [data-v2-pick-starter]');
    if (!stBtn) {
      return;
    }
    const nextStarter = stBtn.dataset['st'] || stBtn.dataset['v2PickStarter'];
    if (!isStarterChoice(nextStarter)) {
      return;
    }
    ev.stopPropagation();
    syncRivalStarterV2(card, nextStarter, data.starterGroup);
    if (ctx?.setStarter) {
      ctx.setStarter(nextStarter, card);
    } else if (typeof window !== 'undefined' && isWindowWithStarterSync(window)) {
      window.setStarter(nextStarter, card);
    } else if (typeof document !== 'undefined') {
      document.documentElement.dataset['starter'] = nextStarter;
      document.querySelectorAll('.sd-card[data-ed-v2-rival="1"]').forEach((other) => {
        if (isHtmlElement(other) && other !== card) {
          syncRivalStarterV2(other, nextStarter);
        }
      });
    }
  });
}
