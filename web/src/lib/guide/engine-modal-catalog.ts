import { normalizeKey } from '../text-utils';
import { canonicalTrainerId, trainerStages } from '../level-caps-data';
import { scrollBehavior } from '../guide-motion';
import { isElement, isHtmlElement, isHtmlInputElement } from '../dom-guards';
import type { DexEntry, Difficulty } from '../types';
import {
  TYPES,
  TYPE_EFF,
  GYM_BADGES,
  MON_IMG,
  TR_SPR_IMG,
  ITEM_ICONS,
  isSpritePackReady,
  trkKeyForTid,
  esc,
  tpill,
  catImg,
} from '../assets';
import {
  MAPS_META,
  MOVES,
  TM_STD,
  TM_EXT,
  ITEMS_DB,
  ABILITIES_DB,
  DEX,
  DEX_IDX,
  coreReady,
  dexIdxReady,
  dexReady,
  trMonsReady,
  getTrainers,
  getTrainerMons,
} from '../data';
import { isTrk } from '../state.svelte';
import { linkifyRewardItemsInDom } from './editorial';
import { resolveGrottoAnchor, resolveMartAnchor, resolveTmAnchor } from '../specific-anchors';
import {
  getFormatMeta,
  cleanTrainerName,
  cleanTrainerRole,
  findTrainerBadge,
  resolveDifficultyTid,
  computeTeamScouting,
} from '../trainer-dossier';
import { TRAINER_PORTRAIT_ART, getTrainerArtUrl, resolveTrainerArtSlug } from '../editorial-art';
import { enableKeyboardAction, encounterIndex, trainerProgress } from './engine-context';
import type {
  GuideDexEntry,
  GuideDomRoot,
  GuideEngineContext,
  GuideMapMeta,
  GuideTrainerRec,
  ModalCatalogController,
  ModalHistoryEntry,
  RenderTeamCardsOptions,
  TileRow,
} from './engine-context';
import {
  _normItemDesc,
  _shortTrLoc,
  _shortTrName,
  _wordBoundIn,
  _wordBoundPrefix,
  getScaledMon,
  renderBattleMove,
  renderTeamCards,
  sanitizeTrainerLabel,
  summaryFor,
  trainerParty,
} from './engine-renderers';

export function createModalCatalogController(ctx: GuideEngineContext): ModalCatalogController {
  const mstate = ctx.modalState;
  const _MOVE_LEARNERS_CACHE: Record<
    string,
    { lv: Array<[DexEntry, number]>; tm: Array<[DexEntry, string]>; egg: DexEntry[] }
  > = Object.create(null);
  const _AB_BEARERS_CACHE: Record<string, Array<[DexEntry, boolean]>> = Object.create(null);

  let _MAP_TITLE_IDX: Array<[string, string, boolean]> | null = null;
  function _resolveItemSourceAnchor(srcText: string, itemKey: string, fullTip?: string): string {
    const s = String(srcText || '').trim();
    const tip = String(fullTip || '').trim();
    if (!s) {
      return '';
    }
    if (/Hidden Grotto|Grotto\s*#/i.test(s)) {
      return resolveGrottoAnchor(`${s} ${tip}`);
    }
    if (/^(?:TM|HM)\d+/i.test(s)) {
      return resolveTmAnchor(s) || 'app-tms';
    }
    if (
      /^[🛒🏛]/u.test(s) ||
      /^🛒\s*(?:Mart:|PokéMarts\b|Unova\s+PokéMarts|Pokémon\s+League\s+Mart)/iu.test(s) ||
      /\bBP\b/iu.test(s)
    ) {
      const martAnc = resolveMartAnchor(s, tip, itemKey);
      if (martAnc) {
        return martAnc;
      }
      return 'app-econ';
    }
    if (/^[💎🔮]/u.test(s) && /₽|market|mall\s*nine|goldenrod|pwt/i.test(`${s} ${tip}`)) {
      const martAnc = resolveMartAnchor(s, tip, itemKey);
      if (martAnc) {
        return martAnc;
      }
    }
    if (/goldenrod/i.test(s)) {
      const martAnc = resolveMartAnchor(s, tip, itemKey);
      if (martAnc) {
        return martAnc;
      }
      return 'zone-1040';
    }
    if (/^(?:Mega Stone|Form Item|Key Tool|Costume|Evo Item|Battle Item|Stat\s*\/?\s*Training)\s*:/i.test(s)) {
      return itemKey ? `ki-${itemKey}` : 'app-megastones';
    }
    if (!_MAP_TITLE_IDX) {
      const mapPairs: Array<[string, string, boolean]> = [];
      const seenFull = new Set<string>();
      const seenBase = new Set<string>();
      const entries = Object.entries(MAPS_META || {}).sort(
        (a, b) => (Number(a[0]) >= 90_000 ? 1 : 0) - (Number(b[0]) >= 90_000 ? 1 : 0),
      );
      for (const [zid, m] of entries) {
        const full = String(m.t || '')
          .toLowerCase()
          .replaceAll(/[’‘]/g, "'")
          .trim();
        if (!full) {
          continue;
        }
        if (!seenFull.has(full)) {
          seenFull.add(full);
          mapPairs.push([full, `zone-${zid}`, true]);
        }
        const base = (full.split(/\s*[ - –(]/)[0] || '').trim();
        if (base.length >= 4 && base !== full && !seenBase.has(base)) {
          seenBase.add(base);
          mapPairs.push([base, `zone-${zid}`, false]);
        }
      }
      mapPairs.sort((a, b) => b[0].length - a[0].length);
      _MAP_TITLE_IDX = mapPairs;
    }
    const low = s.toLowerCase().replaceAll(/[’‘]/g, "'");
    const bodyLow = low.replace(/^[^:]*:\s*/, '');
    const fullClean = bodyLow
      .replace(/^[^\w]+/, '')
      .replaceAll(/\s*\[(?:hidden|later:[^\]]*)\]/gi, '')
      .replaceAll(/\s*\(visible\s*&\s*hidden\)/gi, '')
      .replace(/\s*[×x]\s*\d+\s*$/i, '')
      .trim();
    // Pass 1: exact match on full cleaned map title (preserves sub-maps like "(Inner)", "(B1F)", " -  Summit Trail")
    if (fullClean.length >= 4) {
      for (const [ttl, anc] of _MAP_TITLE_IDX) {
        if (ttl === fullClean) {
          return anc;
        }
      }
    }
    const prefix = (fullClean.split(/[ - –·([]/)[0] || '')
      .replace(/\s+(?:b?\d+f|inner|outer|grounds|lobby)\s*$/i, '')
      .trim();
    // Pass 2: exact match on base prefix, then word-bounded prefix match
    if (prefix.length >= 4) {
      for (const [ttl, anc] of _MAP_TITLE_IDX) {
        if (ttl === prefix) {
          return anc;
        }
      }
      for (const [ttl, anc] of _MAP_TITLE_IDX) {
        if (_wordBoundPrefix(ttl, prefix) || _wordBoundPrefix(prefix, ttl)) {
          return anc;
        }
      }
    }
    // Pass 3: word-bounded substring match (prevents "Route 2" matching "Route 20")
    for (const [ttl, anc] of _MAP_TITLE_IDX) {
      if (ttl.length >= 5 && _wordBoundIn(low, ttl)) {
        return anc;
      }
    }
    // Direct landmark, city, shop, and boss aliases
    if (/mall\s*nine|shopping\s*mall|diantha/i.test(s)) {
      return 'zone-348';
    }
    if (/pwt|world\s*tournament|battle\s*subway/i.test(s)) {
      return 'ch-5';
    }
    if (/castelia['’]?s?\s*park/i.test(s)) {
      return 'zone-500';
    }
    if (/castelia/i.test(s)) {
      return 'ch-3';
    }
    if (/lacunosa/i.test(s)) {
      return 'zone-37002';
    }
    if (/juniper['’]?s?\s*lab|nuvema/i.test(s)) {
      return 'zone-389';
    }
    if (/pok[eé]star|dawn\b/i.test(s)) {
      return 'zone-448';
    }
    if (/small\s*court|big\s*stadium|wattson|valerie|nimbasa/i.test(s)) {
      return 'zone-62';
    }
    if (/nacrene|steven/i.test(s)) {
      return 'zone-16';
    }
    if (/olivine/i.test(s)) {
      return 'zone-1024';
    }
    if (/embedded\s*tower|cianwood/i.test(s)) {
      return 'zone-1079';
    }
    if (/black\s*city|white\s*forest|plasma\s*frigate|alder|cynthia/i.test(s)) {
      return 'ch-10';
    }
    const bossM =
      /\b(cheren|roxie|burgh|elesa|clay|skyla|drayden|marlon|colress|ghetsis|iris|falkner|bugsy|whitney|morty|chuck|jasmine|pryce|clair|lance|red)\b/.exec(
        low,
      );
    if (bossM) {
      return `boss-${bossM[1]}`;
    }
    const chM = /\bCh\.?\s*(\d{1,2})\b/i.exec(s);
    if (chM) {
      return `ch-${chM[1]}`;
    }
    const spM = /\bSplit\s*(\d{1,2})\b/i.exec(s);
    if (spM) {
      const sn = Number(spM[1]);
      if (sn >= 1 && sn <= 9) {
        return `ch-${sn}`;
      }
      if (sn >= 10) {
        return 'ch-10';
      }
    }
    if (/PokéMart|Mart|Dept\.?\s*Store|Market/i.test(s)) {
      return resolveMartAnchor(s, tip, itemKey) || 'app-econ';
    }
    if (/Mega Stone|^[💎🔮🗝👗🧬⚔💊]/u.test(s)) {
      return itemKey ? `ki-${itemKey}` : 'app-megastones';
    }
    return '';
  }

  function jumpToTrainerInGuide(anchorId: string, isZone: boolean): void {
    ctx.modalShell.closeGuideModal({ animate: false });
    if (!anchorId) {
      return;
    }
    ctx.scroll.scrollToAnchor(anchorId, {
      behavior: scrollBehavior(),
      centerIfSmall: !isZone,
      flashClass: isZone ? 'warp-jump-hi' : 'tr-jump-hi',
      updateHash: true,
    });
  }

  function switchTrainerModalDiff(mode: string): void {
    const d: Difficulty = mode === 'easy' || mode === 'challenge' ? mode : 'normal';
    const cur = mstate.gmHistory.at(-1);
    if (cur?.t !== 'tr' || cur.tid === undefined) {
      ctx.preferences.setDifficulty(d);
      return;
    }
    const gm = document.querySelector('#guide-modal');
    const sh = gm ? gm.querySelector<HTMLElement>('.gm-shell') : null;
    if (sh) {
      const curH = sh.offsetHeight;
      if (curH > 120) {
        mstate.trmLockedShellH = Math.max(mstate.trmLockedShellH, curH);
      }
    }
    const gmBody = document.querySelector('#gm-body');
    const trmScroll = gmBody ? gmBody.querySelector('.trm-team-scroll') : null;
    const st = Math.max(trmScroll ? trmScroll.scrollTop || 0 : 0, gmBody ? gmBody.scrollTop || 0 : 0);
    ctx.preferences.setDifficulty(d);
    const nextTid = resolveDifficultyTid(String(cur.tid), d, getTrainers());
    mstate.gmHistory.pop();
    openTrainerModal(nextTid, cur.hi || '', st, true);
  }

  const ENCOUNTER_MOVE_LABEL: Record<string, string> = {
    static: 'Encounter moves',
    trade: 'Trade moves',
    gift: 'Gift moves',
  };

  function upgradeEncounterMoves(root: GuideDomRoot): void {
    const { cards, moves } = encounterIndex;
    for (const hero of root.querySelectorAll<HTMLElement>(
      '.gp-hero[data-dex], .trc-recv[data-dex], .tr-get[data-dex]',
    )) {
      const level = Number(
        hero.dataset['tradeLv'] || /\d+/u.exec(hero.querySelector('.gp-lv-pill')?.textContent || '')?.[0],
      );
      if (!level) {
        continue;
      }
      const host = hero.closest('.trc-swap, .tr-swap') || hero;
      const hostCard = hero.closest('.trc-card, .gift-page');
      if (
        host.nextElementSibling?.classList.contains('encounter-moves') ||
        hostCard?.querySelector('.encounter-moves')
      ) {
        continue;
      }
      const page = hero.closest('.gift-page');
      const trade = !page || page.classList.contains('is-trade');
      const kind = trade ? 'trade' : page.classList.contains('is-static') ? 'static' : 'gift';
      enableKeyboardAction(hero);
      hero.dataset['encounterLevel'] = String(level);
      hero.dataset['encounterKind'] = kind;
      const card = cards[`${hero.dataset['dex']}:${level}`];
      if (!card?.ids.length) {
        continue;
      }
      const rows = card.ids.map((id) => renderBattleMove(id, moves[id], card.types)).join('');
      const label = ENCOUNTER_MOVE_LABEL[kind] || 'Gift moves';
      host.insertAdjacentHTML(
        'afterend',
        `<div class="encounter-moves mb-3 min-w-0 overflow-hidden rounded-lg border border-solid border-border bg-card"><div class="flex items-center justify-between gap-2 border-b border-border bg-muted/50 px-2.5 py-1.5 text-xs font-bold text-foreground"><span>${label} · Lv ${level}</span><span class="flex gap-3 text-[10px] text-muted-foreground"><span>Power</span><span>Acc.</span></span></div>${rows}</div>`,
      );
    }
  }

  function openTrainerModal(
    tid: string | number,
    highlightTmk?: string,
    restoreScroll?: number,
    keepShellHeight?: boolean,
    cardMode?: string,
  ): void {
    if (!keepShellHeight) {
      mstate.trmLockedShellH = 0;
    }
    if (!coreReady || !trMonsReady || !dexIdxReady) {
      ctx.modalShell.prepareModal(
        () => {
          openTrainerModal(tid, highlightTmk, restoreScroll, keepShellHeight, cardMode);
        },
        { trainers: true, indexOnly: true },
      );
      return;
    }
    const tidStr = String(tid || '');
    const trainersMap = getTrainers();
    const tr = trainersMap[tidStr] as GuideTrainerRec | undefined;
    if (!tr) {
      return;
    }

    const rawDiff = cardMode || document.documentElement.dataset['diff'];
    const globalDiff: Difficulty = rawDiff === 'easy' || rawDiff === 'challenge' ? rawDiff : 'normal';
    const isChalNamed = /\(Challenge\)\s*$/i.test(String(tr.n || ''));
    const isNormNamed = /\(Normal\)\s*$/i.test(String(tr.n || ''));
    const hasPairedDiff = isChalNamed || isNormNamed;
    const activeDiff: Difficulty = isChalNamed
      ? 'challenge'
      : isNormNamed && globalDiff === 'challenge'
        ? 'normal'
        : globalDiff;

    const allMons = getTrainerMons();
    const mons = trainerParty(tr, activeDiff);
    const keys = mons.map(({ k }) => k);
    const stages = trainerStages(Number(tid), activeDiff);
    const selectedStage = trainerProgress.get(canonicalTrainerId(Number(tid)));
    const aces =
      keys.length > 0
        ? stages
            .map((row) => {
              const lvs = keys
                .map((k) => {
                  const rawMon = allMons[k];
                  return rawMon ? getScaledMon(rawMon, activeDiff, row.id).lv : 0;
                })
                .filter(Boolean);
              return lvs.length > 0 ? Math.max(...lvs) : 0;
            })
            .filter(Boolean)
        : [];
    const progressHtml =
      stages.length && aces.length
        ? `<label>Johto progress <select onchange="setTrainerStage(${Number(tid)},this.value)">
    <option value="">Reference levels · possible ace Lv ${Math.min(...aces)}–${Math.max(...aces)}</option>
    ${stages.map((r) => `<option value="${r.id}" ${selectedStage === r.id ? 'selected' : ''}>${esc(r.label)}</option>`).join('')}
    </select></label>`
        : '';
    const scouting = computeTeamScouting(mons, TYPES, TYPE_EFF, hasPairedDiff);
    const badge = findTrainerBadge(tr, GYM_BADGES);
    const isMajorBoss = Boolean(badge) || Number(tr.p || 0) >= 3;
    const fmtMeta = getFormatMeta(tr.f, isMajorBoss);
    const roleBase = cleanTrainerRole(tr.r);
    const displayName = sanitizeTrainerLabel(hasPairedDiff ? cleanTrainerName(tr.n) : String(tr.n || 'Trainer'));
    const sprUri =
      tr.s !== null && tr.s !== undefined && TR_SPR_IMG[String(tr.s)]
        ? TR_SPR_IMG[String(tr.s)]
        : 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';

    const jumpBtns: string[] = [];
    const zoneMeta = tr.z ? (MAPS_META[String(tr.z)] as GuideMapMeta | undefined) : undefined;
    if (tr.z && zoneMeta && tr.a !== `zone-${tr.z}`) {
      const _zmPins = zoneMeta.p || [];
      const _tidNum = Number(tidStr);
      const _baseNm = String(tr.n || '')
        .toLowerCase()
        .replace(/^(?:boss trainer|team plasma|team rocket|kimono girl)\s+/i, '')
        .trim();
      const _hasTrainerOnMap =
        Boolean(tr.pin) ||
        _zmPins.some(
          (p) =>
            (p.k === 'trainer' || p.k === 'event') &&
            (Number(p.id) === _tidNum ||
              Number(p.tid) === _tidNum ||
              (_baseNm.length >= 3 && Boolean(p.l) && (p.l || '').toLowerCase().includes(_baseNm))),
        );
      if (_hasTrainerOnMap) {
        jumpBtns.push(
          `<button type="button" class="gm-walk-btn is-sec" onclick="jumpToTrainerInGuide('zone-${tr.z}', true)" title="View Route Map"><svg class="ui-ic" aria-hidden="true"><use href="#ic-map"/></svg><span>Route Map</span></button>`,
        );
      }
    }
    if (tr.a) {
      const isZoneA = tr.a.startsWith('zone-') || tr.a.startsWith('boss-') || tr.a.startsWith('ch-');
      jumpBtns.push(
        `<button type="button" class="gm-walk-btn" onclick="jumpToTrainerInGuide('${esc(tr.a)}', ${isZoneA ? 'true' : 'false'})" title="Jump to this trainer in the Walkthrough"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Walkthrough</span></button>`,
      );
    }

    const cardOpts: RenderTeamCardsOptions = {
      activeDiff,
      fmtMeta,
    };
    if (highlightTmk !== undefined) {
      cardOpts.highlightTmk = highlightTmk;
    }
    const cardsHtml = renderTeamCards(mons, scouting, cardOpts);

    const trTrkKey = trkKeyForTid(tidStr);
    const trDone = isTrk(trTrkKey);

    // Header right-side Difficulty Switcher (only when trainer supports difficulty scaling)
    const navHtml = scouting.hasDiffScaling
      ? `<div class="trm-diff-seg inline-flex items-stretch h-7 p-0.5 gap-0.5 rounded-[6px] bg-[var(--background)] border border-border" role="radiogroup" aria-label="Battle difficulty">` +
        `<button type="button" class="trm-diff-btn is-easy${activeDiff === 'easy' ? ' active' : ''}" role="radio" aria-checked="${activeDiff === 'easy'}" onclick="switchTrainerModalDiff('easy')">Easy</button>` +
        `<button type="button" class="trm-diff-btn is-normal${activeDiff === 'normal' ? ' active' : ''}" role="radio" aria-checked="${activeDiff === 'normal'}" onclick="switchTrainerModalDiff('normal')">Normal</button>` +
        `<button type="button" class="trm-diff-btn is-challenge${activeDiff === 'challenge' ? ' active' : ''}" role="radio" aria-checked="${activeDiff === 'challenge'}" onclick="switchTrainerModalDiff('challenge')">Challenge</button>` +
        `</div>`
      : '';

    const lvRangeStr =
      scouting.minLv && scouting.minLv !== scouting.maxLv
        ? `Lv\u00A0${scouting.minLv}–${scouting.maxLv}`
        : `Lv\u00A0${scouting.maxLv}`;
    const firstDelta = mons.find((m) => m.tm?.lvDelta)?.tm.lvDelta || 0;
    // Always rendered beside the level (invisible at ±0) so switching difficulty never reflows the hero
    const lvDeltaChip =
      firstDelta === 0
        ? `<span class="trm-delta-pill is-zero" aria-hidden="true">+0\u00a0Lv</span>`
        : `<span class="trm-delta-pill ${firstDelta > 0 ? 'is-up' : 'is-dn'}" title="${firstDelta > 0 ? '+' : ''}${firstDelta} levels vs reference">${firstDelta > 0 ? '+' : '−'}${Math.abs(firstDelta)}\u00a0Lv</span>`;

    const badgeHtml = badge
      ? `<span class="trm-gym-badge inline-flex items-center gap-[5px] h-5.5 [padding:0_8px_0_5px] rounded-[4px] bg-[var(--surface-elevated)] border border-border text-foreground font-mono text-[10px] font-bold tracking-[.03em] whitespace-nowrap" title="${esc(badge.name)} · ${esc(badge.region)} Gym #${(badge as { num?: number }).num || ''}"><i class="gb-art trm-badge-art gb-bg-${esc(badge.slug)}" role="img" aria-label="${esc(badge.name)}"></i><span>${esc(badge.name)}</span></span>`
      : `<span class="trm-tag trm-role-tag">${esc(roleBase)}</span>`;

    const locLine = tr.loc
      ? `<span class="trm-loc inline-flex items-center gap-[5px] text-[12.5px] font-extrabold text-foreground min-w-0"><svg class="ui-ic text-muted-foreground" aria-hidden="true"><use href="#ic-pin"/></svg><span>${esc(tr.loc)}${tr.pin ? ` · Pin ${esc(tr.pin)}` : ''}</span></span>`
      : tr.ch
        ? `<span class="trm-loc inline-flex items-center gap-[5px] text-[12.5px] font-extrabold text-foreground min-w-0"><svg class="ui-ic text-muted-foreground" aria-hidden="true"><use href="#ic-compass"/></svg><span>${esc(tr.ch)}</span></span>`
        : '';

    const watch = tr.tough;
    const advice = watch
      ? `<div class="trainer-advice"><span class="tough-badge">${esc(watch.label)}</span> ${activeDiff === 'challenge' ? `<strong>${esc(watch.title)}</strong> ${esc(watch.plan)} ${esc(watch.responses.join(' '))}` : esc(watch.tip)}<div class="mt-1 font-bold">Prize · ${esc(watch.prize)}</div><div>${esc(watch.access)} · ${esc(watch.rest)}</div>${watch.recovery ? 'Two tough teams here. Heal before taking on the second.' : ''}</div>`
      : tr.lesson
        ? `<div class="trainer-advice"><span class="lesson-badge">Specialist</span> ${esc(tr.lesson)}</div>`
        : '';
    const kpiItems = [
      `<span class="trm-kpi"><b>${scouting.count}</b> Pokémon</span>`,
      `<span class="trm-kpi"><b>${lvRangeStr}</b>${lvDeltaChip}</span>`,
      scouting.maxSpe > 0
        ? `<span class="trm-kpi" title="Fastest Pokémon: ${esc(scouting.fastestName)} (${scouting.maxSpe} Speed)">Top Spe <b>${scouting.maxSpe}</b></span>`
        : '',
      scouting.avgBst > 0
        ? `<span class="trm-kpi" title="Average Base Stat Total across team">Avg BST <b>${scouting.avgBst}</b></span>`
        : '',
    ]
      .filter(Boolean)
      .join('<span class="trm-kpi-sep w-px h-[11px] bg-[var(--border)] shrink-0" aria-hidden="true"></span>');

    const scoutWeakHtml =
      scouting.weaknesses.length > 0
        ? scouting.weaknesses
            .map((w) => {
              const tName = TYPES[w.ti] || '';
              const quadNames: string[] = [];
              const dblNames: string[] = [];
              for (const t of w.targets) {
                if (t.mult >= 3.5) {
                  quadNames.push(t.name);
                } else {
                  dblNames.push(t.name);
                }
              }
              const tipParts: string[] = [];
              if (quadNames.length > 0) {
                tipParts.push(`4×: ${quadNames.join(', ')}`);
              }
              if (dblNames.length > 0) {
                tipParts.push(`2×: ${dblNames.join(', ')}`);
              }
              const tip = `${tName} hits ${w.count}/${scouting.count} team members (${tipParts.join(' · ')})`;
              return `<span class="trm-scout-chip${w.quadCount > 0 ? ' is-quad' : ''}" title="${esc(tip)}">${tpill(w.ti)}<span class="trm-scout-cnt text-foreground font-extrabold">${w.count}/${scouting.count}</span>${w.quadCount > 0 ? '<span class="trm-scout-4x">4×</span>' : ''}</span>`;
            })
            .join('')
        : '<span class="trm-scout-none text-[11px] font-semibold text-muted-foreground">Balanced coverage  -  no shared weaknesses</span>';

    const threatBadges = [
      scouting.hasMega
        ? '<span class="trm-threat-pill is-mega"><svg class="ui-ic" aria-hidden="true"><use href="#ic-mega"/></svg>Mega Evo</span>'
        : '',
      scouting.hasShiny ? '<span class="trm-threat-pill is-shiny">Shiny</span>' : '',
      scouting.minSpe > 0 && scouting.maxSpe > scouting.minSpe
        ? `<span class="trm-threat-pill is-spe" title="Team Speed range: ${scouting.minSpe} to ${scouting.maxSpe} (Fastest: ${esc(scouting.fastestName)})"><svg class="ui-ic text-muted-foreground" aria-hidden="true"><use href="#ic-bolt"/></svg>Spe ${scouting.minSpe}–${scouting.maxSpe}</span>`
        : '',
    ]
      .filter(Boolean)
      .join('');

    const scoutHtml =
      `<div class="trm-scout flex items-center justify-between gap-y-2 gap-x-3 flex-wrap py-2 px-4.5 mb-0 rounded-none bg-[var(--surface-elevated)] border-0">` +
      `<div class="trm-scout-l"><span class="trm-scout-lbl text-[9.5px] font-black uppercase tracking-[.07em] text-muted-foreground whitespace-nowrap">Team Weaknesses</span><div class="trm-scout-chips">${scoutWeakHtml}</div></div>${
        threatBadges ? `<div class="trm-scout-r">${threatBadges}</div>` : ''
      }</div>`;

    const heroCbHtml =
      `<label class="trk-pill-lbl trk-action-pill trm-hero-cb${trDone ? ' trk-done' : ''}" data-trk-verb-idle="Defeated" data-trk-verb-done="Defeated" onclick="event.stopPropagation();if(event.detail>0&&document.activeElement instanceof HTMLElement)document.activeElement.blur()" title="${trDone ? 'Defeated: click to unmark (D)' : 'Mark Defeated (D)'}" aria-label="${trDone ? 'Defeated: click to unmark' : 'Mark Defeated'}">` +
      `<input type="checkbox" class="trk-cb" data-trk="${esc(trTrkKey)}"${trDone ? ' checked' : ''}>` +
      `<span class="trk-pill-txt" data-trk-idle="Defeated" data-trk-done="Defeated">Defeated</span>` +
      `<kbd class="trk-kbd" aria-hidden="true">D</kbd></label>`;

    const artSlug = resolveTrainerArtSlug(displayName) || resolveTrainerArtSlug(String(tr.n || ''));
    const artEntry = artSlug ? TRAINER_PORTRAIT_ART[artSlug] : undefined;
    const trainerPortraitHtml = artEntry
      ? `<div class="trm-portrait-stage pointer-events-none select-none absolute inset-y-0 right-0 max-[720px]:hidden z-0 w-[184px] pr-3 flex items-start justify-end overflow-hidden" aria-hidden="true">` +
        `<div class="ed-halftone is-right absolute inset-0 opacity-24 text-[var(--trm-accent,_var(--primary))]"></div>` +
        `<img class="relative z-1 h-[132px] w-auto max-w-none object-contain object-top mt-1 opacity-90 [-webkit-mask-image:linear-gradient(to_bottom,_black_66%,_transparent_100%)] [mask-image:linear-gradient(to_bottom,_black_66%,_transparent_100%)] [filter:drop-shadow(0_6px_12px_rgba(9,9,11,.24))]" src="${esc(getTrainerArtUrl(artEntry.slug))}" alt="" width="${artEntry.width}" height="${artEntry.height}" decoding="async">` +
        `</div>`
      : '';

    const diffBarHtml = scouting.hasDiffScaling
      ? `<div class="trm-diff-bar flex items-center justify-between gap-2 px-4 py-1.5 max-[720px]:px-3 bg-[var(--background)] border-b border-border">` +
        `<span class="trm-diff-lbl font-mono text-[9.5px] font-bold uppercase tracking-[0.12em] text-muted-foreground max-[720px]:hidden">Difficulty</span>` +
        `${navHtml}</div>`
      : '';

    const body =
      `<div class="trm-head shrink-0 p-0 bg-[var(--card)] border-b border-border z-2">` +
      `${diffBarHtml}` +
      `<div class="trm-hero${trDone ? ' trk-done' : ''}${isMajorBoss ? ' is-boss' : ''}${artEntry ? ' has-trm-portrait min-h-[88px]' : ''}" style="--trm-accent:${fmtMeta.accent}">` +
      `${trainerPortraitHtml}` +
      `<div class="trm-ped relative z-10 w-15 h-15 rounded-[6px] shrink-0 bg-[var(--background)] border border-border flex items-center justify-center"><img class="trm-spr ed-pixel-sprite" src="${sprUri}" width="54" height="54" decoding="sync" alt="${esc(displayName)}"></div>` +
      `<div class="trm-info relative z-10 flex-[1_1_260px] min-w-0 flex flex-col gap-1.5${artEntry ? ' min-[721px]:pr-[140px]' : ''}">` +
      `<div class="trm-hero-top">${badgeHtml}<span class="trm-tag trm-fmt-tag ${fmtMeta.cls}">${esc(fmtMeta.label)}</span>${locLine}</div>` +
      `<div class="trm-kpi-row flex items-center gap-[9px] flex-wrap min-h-4.5 font-mono text-[11px] text-muted-foreground font-semibold tabular-nums">${kpiItems}</div>${progressHtml}` +
      `</div></div>${scoutHtml}</div>` +
      `<div class="trm-team-scroll">${advice}<div class="trm-team${mons.length === 1 ? ' trm-team-1' : ''}">${cardsHtml}</div></div>`;

    const kicker = `${tr.ch ? `${tr.ch.toUpperCase()} · ` : ''}${fmtMeta.label.toUpperCase()} BATTLE`;
    const footActsHtml =
      jumpBtns.length > 0
        ? `<div class="gm-foot-acts inline-flex items-center gap-1.5 shrink-0 ml-auto">${jumpBtns.join('')}</div>`
        : `<span class="trm-foot-kbd inline-flex items-center gap-[5px] text-[10.5px] font-bold text-slate-500 whitespace-nowrap shrink-0"><kbd>Esc</kbd> Close</span>`;
    const footHtml =
      `<div class="gm-modal-foot trm-foot">` +
      `<span class="trm-foot-hint inline-flex items-center gap-1.5 min-w-0"><svg class="ui-ic text-muted-foreground" aria-hidden="true"><use href="#ic-bulb"/></svg><span>Click any Pokémon, Ability, Held Item, or Move to inspect full details</span></span>${
        footActsHtml
      }</div>`;
    const trHist: ModalHistoryEntry = { t: 'tr', tid: tidStr, hi: highlightTmk || '' };
    if (cardMode !== undefined) {
      trHist.cardMode = cardMode;
    }
    const trNavHtml = heroCbHtml;
    ctx.modalShell.showGuideModal(kicker, displayName, body, trHist, 'tr', restoreScroll, trNavHtml, footHtml);
    const gmEl = document.querySelector('#guide-modal');
    if (isHtmlElement(gmEl)) {
      const gmNav = gmEl.querySelector('#gm-nav');
      if (isHtmlElement(gmNav)) {
        gmNav.innerHTML = trNavHtml;
        gmNav.classList.toggle('has-nav', Boolean(trNavHtml));
      }
      const gmShell = gmEl.querySelector<HTMLElement>('.gm-shell');
      if (
        gmShell &&
        document.activeElement &&
        document.activeElement !== gmShell &&
        gmEl.contains(document.activeElement)
      ) {
        gmShell.focus({ preventScroll: true });
      }
      const gmTitleEl = gmEl.querySelector<HTMLElement>('#gm-title');
      if (gmTitleEl) {
        gmTitleEl.style.fontFamily = 'var(--font-display)';
        gmTitleEl.style.fontVariationSettings = '"opsz" 48, "wght" 750, "SOFT" 0, "WONK" 0';
        gmTitleEl.style.letterSpacing = '-0.02em';
      }
      linkifyRewardItemsInDom(gmEl);
      const gmKickerEl = gmEl.querySelector<HTMLElement>('#gm-kicker');
      if (gmKickerEl) {
        gmKickerEl.style.fontFamily = 'var(--font-mono)';
        gmKickerEl.style.letterSpacing = '0.1em';
      }
      for (const sprImg of gmEl.querySelectorAll<HTMLImageElement>('.trm-mon-spr, .trm-mon img, .trm-spr')) {
        sprImg.classList.add('ed-pixel-sprite');
      }
      if (mstate.trmLockedShellH > 0) {
        const shEl = gmEl.querySelector<HTMLElement>('.gm-shell');
        if (shEl) {
          shEl.style.height = `${mstate.trmLockedShellH}px`;
        }
      }
    }
  }

  const _DEX_FORM_SUFFIX: Record<number, string> = {
    1291: 'Combat',
    1292: 'Blaze',
    1293: 'Aqua',
    1440: 'Male',
    1441: 'Female',
    1491: 'Curly',
    1492: 'Droopy',
    1493: 'Stretchy',
    1500: 'Single Strike',
    1501: 'Rapid Strike',
  };
  function _displayDexName(p: DexEntry | null | undefined): string {
    if (!p) {
      return '';
    }
    const suf = _DEX_FORM_SUFFIX[p.i];
    return suf ? `${p.n} (${suf})` : p.n;
  }
  function _gmMonTileHtml(p: DexEntry, metaBadgeHtml?: string, extraAttr?: string): string {
    const dispNm = _displayDexName(p);
    const spr = MON_IMG[p.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
    const typeBadges = (p.t || []).map(tpill).join('');
    return (
      `<div role="button" tabindex="0" data-keyboard-action class="gm-mon-tile flex items-center gap-2.5 py-2 px-3 bg-[var(--card)] border-0 rounded-none cursor-pointer min-w-0 [transition:background_.12s_ease]" data-dex="${p.i}" data-q="${esc(dispNm.toLowerCase())}"${extraAttr || ''}>` +
      `<img class="gm-tile-spr w-8 h-8 object-contain [image-rendering:pixelated] shrink-0" src="${spr}" alt="${esc(dispNm)}" decoding="sync">` +
      `<div class="gm-mon-tile-info">` +
      `<span class="gm-mon-tile-nm" title="${esc(dispNm)}">${esc(dispNm)}</span>` +
      `<div class="gm-mon-tile-sub flex items-center gap-1 flex-wrap">${typeBadges}</div>` +
      `</div>${metaBadgeHtml || ''}</div>`
    );
  }
  // Search the complete dataset, but only build sprites and type badges near the viewport.
  const tileBatch = 48;
  const tileFilters = new WeakMap<Element, (query: string) => void>();
  function tileMarkup({ p, badge, tab }: TileRow): string {
    return _gmMonTileHtml(p, badge, ` data-gm-item="1" data-gm-tab="${tab || ''}"`);
  }
  function firstTiles(rows: TileRow[], tab: string): string {
    return rows
      .filter((row) => tab === 'all' || row.tab === tab)
      .slice(0, tileBatch)
      .map(tileMarkup)
      .join('');
  }
  function bindTileGrid(rows: TileRow[]): void {
    const grid = document.querySelector('#gm-body .gm-mon-grid');
    if (!isHtmlElement(grid)) {
      return;
    }
    const scroller = grid.closest<HTMLElement>('.gm-list-scroll') || grid;
    const root = grid.closest('.gm-comp-sec');
    const empty = grid.querySelector('.gm-empty-state');
    if (!isHtmlElement(root) || !isHtmlElement(empty)) {
      return;
    }
    let matches = rows.filter((row) => root.dataset['activeTab'] === 'all' || root.dataset['activeTab'] === row.tab);
    let count = grid.childElementCount - 1;
    const append = (): void => {
      if (count >= matches.length) {
        return;
      }
      const batch = matches.slice(count, count + tileBatch);
      empty.insertAdjacentHTML('beforebegin', batch.map(tileMarkup).join(''));
      count += batch.length;
      ctx.modalShell.updateOneScrollEdge(scroller);
    };
    scroller.addEventListener(
      'scroll',
      () => {
        if (scroller.scrollHeight - scroller.scrollTop < scroller.clientHeight * 2) {
          append();
        }
      },
      { passive: true },
    );
    grid.addEventListener('focusin', (event) => {
      if (isElement(event.target) && event.target.closest('.gm-mon-tile')?.nextElementSibling === empty) {
        append();
      }
    });
    tileFilters.set(root, (query: string) => {
      const tab = root.dataset['activeTab'];
      matches = rows.filter(
        (row) => (tab === 'all' || row.tab === tab) && (!query || _displayDexName(row.p).toLowerCase().includes(query)),
      );
      grid.replaceChildren(empty);
      empty.hidden = matches.length !== 0;
      scroller.scrollTop = 0;
      count = 0;
      append();
    });
  }
  function _gmFilterList(inp: HTMLInputElement | null | undefined): void {
    const root = inp?.closest('.gm-comp-sec');
    if (!isHtmlElement(root)) {
      return;
    }
    const q = String(inp?.value || '')
      .trim()
      .toLowerCase();
    const filterFn = tileFilters.get(root);
    if (filterFn) {
      filterFn(q);
      return;
    }
    const activeTab = root.dataset['activeTab'] || 'all';
    const items = root.querySelectorAll('[data-gm-item]');
    let shown = 0;
    items.forEach((el) => {
      if (!isHtmlElement(el)) {
        return;
      }
      const tabOk = activeTab === 'all' || (el.dataset['gmTab'] || '') === activeTab;
      const qOk = !q || (el.dataset['q'] || '').includes(q);
      const vis = tabOk && qOk;
      el.hidden = !vis;
      if (vis) {
        shown++;
      }
    });
    const emptyEl = root.querySelector('.gm-empty-state');
    if (isHtmlElement(emptyEl)) {
      emptyEl.hidden = shown > 0;
    }
    const sc = root.querySelector('.gm-list-scroll');
    if (isHtmlElement(sc)) {
      sc.scrollTop = 0;
      ctx.modalShell.updateOneScrollEdge(sc);
    }
  }
  function _gmSwitchCompTab(btn: Element | null | undefined, tabKey: string): void {
    const root = btn?.closest('.gm-comp-sec');
    if (!isHtmlElement(root)) {
      return;
    }
    root.dataset['activeTab'] = tabKey;
    root.querySelectorAll('.gm-seg-btn').forEach((b) => {
      const on = b === btn;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    const inp = root.querySelector('.gm-search-inp');
    const filterFn = tileFilters.get(root);
    if (!inp && filterFn) {
      filterFn('');
      return;
    }
    if (isHtmlInputElement(inp)) {
      _gmFilterList(inp);
    } else {
      const items = root.querySelectorAll('[data-gm-item]');
      let shown = 0;
      items.forEach((el) => {
        if (!isHtmlElement(el)) {
          return;
        }
        const vis = tabKey === 'all' || (el.dataset['gmTab'] || '') === tabKey;
        el.hidden = !vis;
        if (vis) {
          shown++;
        }
      });
      const emptyEl = root.querySelector('.gm-empty-state');
      if (isHtmlElement(emptyEl)) {
        emptyEl.hidden = shown > 0;
      }
      const sc = root.querySelector('.gm-list-scroll');
      if (isHtmlElement(sc)) {
        sc.scrollTop = 0;
        ctx.modalShell.updateOneScrollEdge(sc);
      }
    }
  }

  let _TM_BY_MID: Record<number, Array<{ ext: boolean; bit: number; code: string }>> | null = null;
  function _getTmIndexForMid(mid: number): Array<{ ext: boolean; bit: number; code: string }> {
    if (!_TM_BY_MID) {
      _TM_BY_MID = {};
      for (const [k, t] of Object.entries(TM_STD || {})) {
        if (t?.[3]) {
          (_TM_BY_MID[t[3]] = _TM_BY_MID[t[3]] || []).push({ ext: false, bit: Number(k), code: t[0] });
        }
      }
      for (const [k, t] of Object.entries(TM_EXT || {})) {
        if (t?.[3]) {
          (_TM_BY_MID[t[3]] = _TM_BY_MID[t[3]] || []).push({ ext: true, bit: Number(k), code: t[0] });
        }
      }
    }
    return _TM_BY_MID[mid] || [];
  }

  function openItemModal(itemKey: string, restoreScroll?: number): void {
    if (!coreReady || !dexIdxReady) {
      ctx.modalShell.prepareModal(
        () => {
          openItemModal(itemKey, restoreScroll);
        },
        { indexOnly: true },
      );
      return;
    }
    const ik = normalizeKey(itemKey);
    const it = ITEMS_DB[ik];
    if (!it) {
      return;
    }
    const [nm, prRx, prBs, desc, srcs, tmMid, megaPidx] = it;
    const ic = ITEM_ICONS[ik]
      ? `<div class="gm-item-ped w-13 h-13 rounded-[6px] shrink-0 bg-[var(--background)] border border-border flex items-center justify-center"><img src="${ITEM_ICONS[ik]}" alt="${esc(nm)}" decoding="sync"></div>`
      : '';
    const prPill =
      prRx > 0
        ? prRx !== prBs
          ? `<span class="gm-meta-pill is-price"><span class="gm-price-old line-through opacity-62 font-bold">₽${prBs.toLocaleString()}</span> ₽${prRx.toLocaleString()}</span>`
          : `<span class="gm-meta-pill is-price">₽${prRx.toLocaleString()}</span>`
        : '<span class="gm-meta-pill is-muted">World / Event Only</span>';
    let extraHtml = '';
    const mp = megaPidx && summaryFor(megaPidx);
    if (mp) {
      const mUri = MON_IMG[mp.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
      extraHtml +=
        `<div class="gm-mega-card flex items-center justify-between gap-3 shrink-0 bg-[var(--surface-elevated)] border-0 border-b border-border [box-shadow:inset_3px_0_0_var(--primary)] rounded-none py-2.5 px-4.5 mb-0 cursor-pointer [transition:background_.13s]" role="button" tabindex="0" data-dex="${mp.i}">` +
        `<div class="gm-mega-l flex items-center gap-[11px] min-w-0">` +
        `<img class="gm-mega-spr" src="${mUri}" alt="${esc(mp.n)}" decoding="sync">` +
        `<div class="min-w-0">` +
        `<div class="gm-mega-k">Mega Evolution Target</div>` +
        `<div class="gm-mega-nm">${esc(mp.n)}</div>` +
        `<div class="gm-mega-sub flex items-center gap-1.5 flex-wrap text-[11.5px] text-muted-foreground">${mp.t.map(tpill).join('')}<span>BST <b>${mp.st?.[6] ?? 0}</b> · ${esc(mp.ab[0] || '')}</span></div>` +
        `</div></div>` +
        `<span class="gm-mega-cta shrink-0 font-mono text-[10px] font-bold uppercase tracking-[.06em] py-1 px-2.5 rounded-[4px] bg-[var(--card)] border border-border text-foreground whitespace-nowrap">Inspect</span></div>`;
    }
    const mvEntry = tmMid ? MOVES[tmMid] : undefined;
    if (tmMid && mvEntry) {
      const bp = mvEntry[3] > 1 ? mvEntry[3] : mvEntry[3] === 1 ? 'Var' : ' - ';
      const acc = mvEntry[4] >= 1 && mvEntry[4] <= 100 ? `${mvEntry[4]}%` : ' - ';
      const _d1 = _normItemDesc(desc);
      const _d2 = _normItemDesc(mvEntry[6]);
      const _isDupDesc = !_d2 || _d1 === _d2 || _d1.slice(0, 32) === _d2.slice(0, 32);
      const mvDesc = _isDupDesc ? '' : mvEntry[6];
      extraHtml +=
        `<div class="gm-comp-card gm-tm-link-card" role="button" tabindex="0" data-move-link="${tmMid}">` +
        `<div class="gm-mv-head flex items-center justify-between gap-3 flex-wrap px-5 py-2.5 border-b border-border">` +
        `<div class="gm-mv-badges inline-flex items-center gap-1.5 flex-wrap">${tpill(mvEntry[1])} ${catImg(mvEntry[2])}<span class="gm-tm-mv-nm text-[12.5px] font-bold text-muted-foreground">Teaches <b>${esc(mvEntry[0])}</b></span></div>` +
        `<div class="gm-mv-stats-wrap inline-flex items-center gap-2.5 flex-wrap">` +
        `<div class="gm-mv-stats-inline">` +
        `<span class="gm-stat-chip"><span>BP</span><b>${bp}</b></span>` +
        `<span class="gm-stat-chip"><span>Acc</span><b>${acc}</b></span>` +
        `<span class="gm-stat-chip"><span>PP</span><b>${mvEntry[5] || ' - '}</b></span>` +
        `</div>` +
        `<span class="gm-link-cta text-[11px] font-semibold text-primary whitespace-nowrap">Inspect Move</span>` +
        `</div></div>${mvDesc ? `<p class="gm-effect-txt gm-effect-sub px-5 py-2.5">${esc(mvDesc)}</p>` : ''}</div>`;
    }
    const srcItems = srcs.map((s) => {
      const raw = String(s || '').trim();
      const parts = raw.split('||');
      const st = (parts[0] || '').trim();
      const fullTip = (parts[1] || '').trim();
      const cleanLead = st.replace(/^[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\s\uFE0F]+/u, '').trim();
      const colon = cleanLead.indexOf(':');
      const bracketIdx = cleanLead.search(/[[(]/);
      const hasPrefix = colon > 0 && colon < 22 && (bracketIdx < 0 || colon < bracketIdx);
      const prefix = hasPrefix ? cleanLead.slice(0, colon).trim() : '';
      let bodyTxt = hasPrefix ? cleanLead.slice(colon + 1).trim() : cleanLead;

      // Detect clean semantic source kind (check explicit prefix first; use /u alternation for surrogate-pair emojis!)
      const isGrotto = /^hidden grotto/i.test(cleanLead) || /^(?:🌿|🌳)/u.test(st);
      const isHidden = !isGrotto && (/^hidden$/i.test(prefix) || /\[Hidden\]/i.test(bodyTxt));
      const isPickup = !isGrotto && !isHidden && /^pickup$/i.test(prefix);
      const isShop =
        !isGrotto &&
        !isHidden &&
        !isPickup &&
        (/^mart$|^shop$|^vendor$|^bp$/i.test(prefix) ||
          /^(?:🛒|🏪|🏬|🏛)/u.test(st) ||
          /\b(?:PokéMart|Department Store|Dept\.|Shopping Mall|PWT)\b/i.test(cleanLead));
      const isSpecial =
        !isShop &&
        !isHidden &&
        !isPickup &&
        !isGrotto &&
        (/^(?:⭐|🎁|🤝|💎|🔮|🗝|👗|🧬|⚔|💊|🪶)/u.test(st) ||
          /\b(?:Gift|Reward|Mega|Boss|Trade|Event)\b/i.test(cleanLead));

      const cat = isShop ? 'shop' : isSpecial ? 'special' : 'world';
      let badgeLbl = 'World';
      let badgeCls = 'is-world';
      let badgeIc = 'map';
      if (isShop) {
        badgeLbl = 'Mart';
        badgeCls = 'is-mart';
        badgeIc = 'mart';
      } else if (isHidden) {
        badgeLbl = 'Hidden';
        badgeCls = 'is-hidden';
        badgeIc = 'search';
      } else if (isGrotto) {
        badgeLbl = 'Grotto';
        badgeCls = 'is-grotto';
        badgeIc = 'grotto';
      } else if (isPickup) {
        badgeLbl = 'Pickup';
        badgeCls = 'is-pickup';
        badgeIc = 'bag';
      } else if (isSpecial) {
        badgeLbl = st.startsWith('💎') ? 'Mega' : /Gift|Reward/i.test(cleanLead) ? 'Gift' : 'Event';
        badgeCls = 'is-special';
        badgeIc = st.startsWith('💎') ? 'mega' : 'gift';
      }

      // Strip redundant "[Hidden]" tag when badge already says Hidden
      bodyTxt = bodyTxt.replaceAll(/\s*\[Hidden\]/gi, '').trim();

      // Extract trailing quantity (e.g. "×3") into a crisp tabular pill
      let qtyTxt = '';
      const qtyM = /\s*(×\s*\d+)\s*$/.exec(bodyTxt);
      if (qtyM?.[1]) {
        qtyTxt = qtyM[1].replaceAll(/\s+/g, '');
        bodyTxt = bodyTxt.slice(0, qtyM.index).trim();
      }

      // Split parenthetical subtitle (including nested parens) or dash subtitle cleanly for fast scanning
      let mainTitle = bodyTxt;
      let subTitle = '';
      const openParenIdx = bodyTxt.indexOf('(');
      let matchedOuterParen = false;
      if (openParenIdx >= 3 && bodyTxt.endsWith(')')) {
        let depth = 0;
        let closeIdx = -1;
        for (let i = openParenIdx; i < bodyTxt.length; i++) {
          const ch = bodyTxt[i];
          if (ch === '(') {
            depth++;
          } else if (ch === ')') {
            depth--;
            if (depth === 0) {
              closeIdx = i;
              break;
            }
          }
        }
        if (closeIdx === bodyTxt.length - 1) {
          const candidateMain = bodyTxt.slice(0, openParenIdx).trim();
          const candidateSub = bodyTxt.slice(openParenIdx + 1, closeIdx).trim();
          if (candidateMain.length >= 3 && candidateSub.length >= 3) {
            mainTitle = candidateMain;
            subTitle = candidateSub
              .replaceAll(/\(([^()]+)\)/g, (full, inner: string) => {
                if (!inner.includes('/')) {
                  return full;
                }
                const seen = new Set<string>();
                const deduped: string[] = [];
                for (const part of inner.split('/')) {
                  const trimmed = part.trim();
                  if (!trimmed) {
                    continue;
                  }
                  const key = trimmed.toLowerCase();
                  if (!seen.has(key)) {
                    seen.add(key);
                    deduped.push(trimmed);
                  }
                }
                return deduped.length > 0 ? `(${deduped.join(' / ')})` : full;
              })
              .replace(/,\s*(Visible\s*&\s*Hidden|Visible|Hidden)$/i, ' · $1');
            matchedOuterParen = true;
          }
        }
      }
      if (!matchedOuterParen && bodyTxt.includes('  -  ')) {
        const idxDash = bodyTxt.indexOf('  -  ');
        mainTitle = bodyTxt.slice(0, idxDash).trim();
        subTitle = bodyTxt.slice(idxDash + 5).trim();
      }
      if (fullTip && fullTip !== mainTitle && fullTip !== bodyTxt && !subTitle && mainTitle.endsWith('…')) {
        mainTitle = fullTip;
      }

      const anc =
        _resolveItemSourceAnchor(st, ik, fullTip) || (fullTip ? _resolveItemSourceAnchor(fullTip, ik, st) : '');
      const jumpAttr = anc ? ` role="button" tabindex="0" data-guide-jump="${esc(anc)}"` : '';
      const linkCls = anc ? ' is-link' : '';
      const tipAttr = fullTip && fullTip !== mainTitle && fullTip !== subTitle ? ` title="${esc(fullTip)}"` : '';
      const badgeHtml = `<span class="gm-loc-badge ${badgeCls}"><svg class="ui-ic" aria-hidden="true"><use href="#ic-${badgeIc}"/></svg><span>${badgeLbl}</span></span>`;
      const subHtml = subTitle
        ? `<span class="gm-loc-sub text-[11px] font-medium text-muted-foreground leading-[1.3] whitespace-nowrap overflow-hidden text-ellipsis">${esc(subTitle)}</span>`
        : '';
      const rightHtml =
        qtyTxt || anc
          ? `<span class="gm-loc-right">${qtyTxt ? `<span class="gm-loc-qty inline-flex items-center justify-center h-5 py-0 px-1.5 rounded-[3px] font-mono text-[10px] font-bold tabular-nums bg-[var(--surface-elevated)] border border-border text-muted-foreground">${esc(qtyTxt)}</span>` : ''}${anc ? '<span class="gm-loc-arrow icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span>' : ''}</span>`
          : '';
      return {
        cat,
        anc,
        html:
          `<div class="gm-loc-row${linkCls}" data-gm-item="1" data-gm-tab="${cat}" data-q="${esc(`${st} ${fullTip}`.toLowerCase())}"${jumpAttr}${tipAttr}>` +
          `${badgeHtml}<div class="gm-loc-txt flex-1 min-w-0 flex flex-col gap-px"><span class="gm-loc-name">${esc(mainTitle)}</span>${subHtml}</div>${rightHtml}</div>`,
      };
    });
    const primaryItemAnc =
      (srcItems.find((x) => x.anc && !x.anc.startsWith('app-')) || srcItems.find((x) => x.anc))?.anc || '';
    const shopCnt = srcItems.filter((x) => x.cat === 'shop').length;
    const worldCnt = srcItems.filter((x) => x.cat === 'world').length;
    const specCnt = srcItems.filter((x) => x.cat === 'special').length;
    const nonEmptyCats = [shopCnt > 0, worldCnt > 0, specCnt > 0].filter(Boolean).length;
    const itemTabs =
      nonEmptyCats > 1
        ? `<div class="gm-seg-bar" role="tablist">` +
          `<button type="button" class="gm-seg-btn active" role="tab" aria-selected="true" onclick="_gmSwitchCompTab(this,'all')">All <span>${srcItems.length}</span></button>${
            shopCnt
              ? `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'shop')">Shops <span>${shopCnt}</span></button>`
              : ''
          }${
            worldCnt
              ? `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'world')">Pickups <span>${worldCnt}</span></button>`
              : ''
          }${
            specCnt
              ? `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'special')">Gifts &amp; Events <span>${specCnt}</span></button>`
              : ''
          }</div>`
        : `<div class="gm-sec-ttl">Where to Find / Buy <span class="gm-sec-cnt inline-flex items-center justify-center min-w-5 h-4.5 py-0 px-1.5 rounded-[3px] font-mono text-[10px] font-bold bg-[var(--surface-elevated)] border border-border text-muted-foreground tabular-nums">${srcItems.length}</span></div>`;
    const itemSearch =
      srcItems.length >= 6
        ? `<input type="search" class="gm-search-inp" placeholder="Filter locations…" oninput="_gmFilterList(this)" aria-label="Filter item locations">`
        : '';
    const srcSecHtml =
      srcItems.length > 0
        ? `<div class="gm-comp-sec" data-active-tab="all">` +
          `<div class="gm-comp-toolbar flex items-center justify-between gap-2.5 flex-wrap shrink-0 px-5 bg-[var(--card)] border-b border-border min-h-[38px]">${itemTabs}${itemSearch}</div>` +
          `<div class="sc-shell gm-list-shell gm-list-clean"><div class="gm-list-scroll sc-mask-y"><div class="gm-loc-rows">${srcItems.map((x) => x.html).join('')}<div class="gm-empty-state" hidden>No matching locations.</div></div></div></div>` +
          `</div>`
        : `<div class="gm-empty-box m-4 py-5 px-4 rounded-[6px] border border-dashed border-border bg-[var(--card)] text-[12px] text-muted-foreground text-center">Obtained via story events, gifts, or NPCs · check chapter checklists &amp; maps.</div>`;
    const body =
      `<div class="gm-comp-card gm-item-hero">${ic}<div class="gm-item-info flex-1 min-w-0 flex flex-col gap-1.5"><p class="gm-effect-txt">${esc(desc || 'In-game item.')}</p>` +
      `<div class="gm-price-row">${prPill}${srcs.length ? `<span class="gm-meta-pill">${srcs.length} ${srcs.length === 1 ? 'Location' : 'Locations'}</span>` : ''}</div>` +
      `</div></div>${extraHtml}${srcSecHtml}`;
    const itemFootHtml = primaryItemAnc
      ? `<div class="gm-modal-foot"><span class="trm-foot-hint inline-flex items-center gap-1.5 min-w-0"><svg class="ui-ic text-muted-foreground" aria-hidden="true"><use href="#ic-bulb"/></svg><span>Click any location above to jump directly to its map or section</span></span><div class="gm-foot-acts inline-flex items-center gap-1.5 shrink-0 ml-auto"><button type="button" class="gm-walk-btn" onclick="jumpToGuideAnchor('${esc(primaryItemAnc)}')" title="Jump to primary location in the Walkthrough"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Walkthrough</span></button></div></div>`
      : '';
    ctx.modalShell.showGuideModal(
      'ITEM DIRECTORY',
      nm,
      body,
      { t: 'item', k: ik },
      'item',
      restoreScroll,
      '',
      itemFootHtml,
    );
    const gmNav = document.querySelector('#guide-modal #gm-nav');
    if (isHtmlElement(gmNav)) {
      gmNav.innerHTML = '';
      gmNav.classList.remove('has-nav');
    }
    const gmShell = document.querySelector<HTMLElement>('#guide-modal .gm-shell');
    if (gmShell && document.activeElement && document.activeElement !== gmShell) {
      gmShell.focus({ preventScroll: true });
    }
  }

  function openMoveModal(mid: number | string, restoreScroll?: number, _sprTried?: boolean): void {
    if (!coreReady || !dexReady || (!isSpritePackReady() && !_sprTried)) {
      ctx.modalShell.prepareModal(
        () => {
          openMoveModal(mid, restoreScroll, true);
        },
        { sprites: true },
      );
      return;
    }
    const midKey = String(mid);
    const mv = MOVES[midKey];
    if (!mv) {
      return;
    }
    const [nm, tp, cat, bp, acc, pp, desc, _rxNote, tmLbl] = mv;
    const bpStr = bp > 1 ? String(bp) : bp === 1 ? 'Var' : ' - ';
    const accStr = acc >= 1 && acc <= 100 ? `${acc}%` : ' - ';
    const ppStr = pp ? String(pp) : ' - ';
    const tmLblStr = tmLbl ? String(tmLbl) : '';
    const tmBadge = tmLblStr
      ? `<span class="clk-inline gm-tm-pill" role="button" tabindex="0" data-item-link="${esc(normalizeKey(tmLblStr))}">${esc(tmLblStr)}</span>`
      : '';

    let pack = _MOVE_LEARNERS_CACHE[midKey];
    if (!pack) {
      const lvList: Array<[DexEntry, number]> = [];
      const tmList: Array<[DexEntry, string]> = [];
      const eggList: DexEntry[] = [];
      const seenLv = new Set<string>();
      const seenTm = new Set<number>();
      const seenEgg = new Set<number>();
      const tmRefs = _getTmIndexForMid(Number(mid));
      for (const pRaw of DEX) {
        const p = pRaw as GuideDexEntry;
        if (p.m) {
          continue;
        }
        const isCosmForm = /\(Form\s*\d+\)$/i.test(p.n);
        const hit = (p.ls || []).find((x) => Number(x[1]) === Number(mid));
        if (hit && hit[0] !== undefined) {
          const dk = `${p.d}:${hit[0]}`;
          if (!isCosmForm || !seenLv.has(dk)) {
            seenLv.add(dk);
            lvList.push([pRaw, hit[0]]);
          }
        }
        if (tmRefs.length > 0) {
          let tmCode = '';
          for (const tr of tmRefs) {
            const arr = tr.ext ? p.xt : p.tm;
            if (arr?.includes(tr.bit)) {
              tmCode = tr.code;
              break;
            }
          }
          if (tmCode && (!isCosmForm || !seenTm.has(p.d))) {
            seenTm.add(p.d);
            tmList.push([pRaw, tmCode]);
          }
        }
        if ((p.eg || []).some((em) => Number(em) === Number(mid))) {
          if (!isCosmForm || !seenEgg.has(p.d)) {
            seenEgg.add(p.d);
            eggList.push(pRaw);
          }
        }
      }
      // Sort Level-Up learners by level ascending (Evo first, then Lv 1, 5, 10...), then Dex #
      lvList.sort((a, b) => a[1] - b[1] || a[0].d - b[0].d || a[0].i - b[0].i);
      pack = { lv: lvList, tm: tmList, egg: eggList };
      _MOVE_LEARNERS_CACHE[midKey] = pack;
    }

    const defTab = pack.lv.length > 0 ? 'lv' : pack.tm.length > 0 ? 'tm' : pack.egg.length > 0 ? 'egg' : 'lv';
    const totalAny = pack.lv.length + pack.tm.length + pack.egg.length;
    const tabBtns = [
      pack.lv.length > 0
        ? `<button type="button" class="gm-seg-btn${defTab === 'lv' ? ' active' : ''}" role="tab" aria-selected="${defTab === 'lv'}" onclick="_gmSwitchCompTab(this,'lv')">Level-Up <span>${pack.lv.length}</span></button>`
        : '',
      pack.tm.length > 0
        ? `<button type="button" class="gm-seg-btn${defTab === 'tm' ? ' active' : ''}" role="tab" aria-selected="${defTab === 'tm'}" onclick="_gmSwitchCompTab(this,'tm')">TM / HM <span>${pack.tm.length}</span></button>`
        : '',
      pack.egg.length > 0
        ? `<button type="button" class="gm-seg-btn${defTab === 'egg' ? ' active' : ''}" role="tab" aria-selected="${defTab === 'egg'}" onclick="_gmSwitchCompTab(this,'egg')">Egg <span>${pack.egg.length}</span></button>`
        : '',
    ]
      .filter(Boolean)
      .join('');

    const learners: TileRow[] = [
      ...pack.lv.map(([p, lv]) => ({
        p,
        tab: 'lv',
        badge: `<span class="gm-lv-tag${lv === 0 ? ' is-evo' : ''}">${lv === 0 ? 'Evo' : 'Lv ' + lv}</span>`,
      })),
      ...pack.tm.map(([p, code]) => ({ p, tab: 'tm', badge: `<span class="gm-lv-tag is-tm">${esc(code)}</span>` })),
      ...pack.egg.map((p) => ({ p, tab: 'egg', badge: '<span class="gm-lv-tag is-egg">Egg</span>' })),
    ];
    const learnersSec = totalAny
      ? `<div class="gm-comp-sec" data-active-tab="${defTab}">` +
        `<div class="gm-comp-toolbar flex items-center justify-between gap-2.5 flex-wrap shrink-0 px-5 bg-[var(--card)] border-b border-border min-h-[38px]">` +
        `<div class="gm-seg-bar" role="tablist">${tabBtns}</div>` +
        `<input type="search" class="gm-search-inp" placeholder="Filter Pokémon…" oninput="_gmFilterList(this)" aria-label="Filter compatible Pokémon">` +
        `</div>` +
        `<div class="sc-shell gm-list-shell gm-list-clean"><div class="gm-list-scroll sc-mask-y"><div class="gm-mon-grid">${firstTiles(learners, defTab)}<div class="gm-empty-state" hidden>No matching Pokémon found.</div></div></div></div>` +
        `</div>`
      : `<div class="gm-empty-box m-4 py-5 px-4 rounded-[6px] border border-dashed border-border bg-[var(--card)] text-[12px] text-muted-foreground text-center">Signature / Tutor-only move · not learned via standard Level-Up, TM, or Egg.</div>`;

    const body =
      `<div class="gm-comp-card gm-mv-hero">` +
      `<div class="gm-mv-head flex items-center justify-between gap-3 flex-wrap px-5 py-3 bg-[var(--card)] border-b border-border">` +
      `<div class="gm-mv-badges inline-flex items-center gap-1.5 flex-wrap">${tpill(tp)}${catImg(cat)}${tmBadge}</div>` +
      `<div class="gm-mv-stats-inline">` +
      `<span class="gm-stat-chip"><span>Power</span><b>${bpStr}</b></span>` +
      `<span class="gm-stat-chip"><span>Acc</span><b>${accStr}</b></span>` +
      `<span class="gm-stat-chip"><span>PP</span><b>${ppStr}</b></span>` +
      `</div></div>` +
      `<p class="gm-effect-txt gm-mv-desc">${esc(desc || 'No in-game move description found.')}</p>` +
      `</div>${learnersSec}`;
    const tmAnc = tmLblStr ? resolveTmAnchor(tmLblStr) || 'app-tms' : '';
    const mvFootHtml = tmLblStr
      ? `<div class="gm-modal-foot"><span class="trm-foot-hint inline-flex items-center gap-1.5 min-w-0"><svg class="ui-ic text-muted-foreground" aria-hidden="true"><use href="#ic-bulb"/></svg><span>Taught via ${esc(tmLblStr)} · click any Pokémon to inspect full learnset</span></span><div class="gm-foot-acts inline-flex items-center gap-1.5 shrink-0 ml-auto"><button type="button" class="gm-walk-btn" onclick="jumpToGuideAnchor('${esc(tmAnc)}')" title="Jump to ${esc(tmLblStr)} in TM &amp; HM Directory"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>${esc(tmLblStr)} Location</span></button></div></div>`
      : '';
    ctx.modalShell.showGuideModal(
      'MOVE COMPENDIUM',
      nm,
      body,
      { t: 'move', m: Number(mid) },
      'move',
      restoreScroll,
      '',
      mvFootHtml,
    );
    const gmNav = document.querySelector('#guide-modal #gm-nav');
    if (isHtmlElement(gmNav)) {
      gmNav.innerHTML = '';
      gmNav.classList.remove('has-nav');
    }
    const gmShell = document.querySelector<HTMLElement>('#guide-modal .gm-shell');
    if (gmShell && document.activeElement && document.activeElement !== gmShell) {
      gmShell.focus({ preventScroll: true });
    }
    bindTileGrid(learners);
  }

  function openAbilityModal(abKey: string, restoreScroll?: number, _sprTried?: boolean): void {
    if (!coreReady || !dexIdxReady || (!isSpritePackReady() && !_sprTried)) {
      ctx.modalShell.prepareModal(
        () => {
          openAbilityModal(abKey, restoreScroll, true);
        },
        { sprites: true, indexOnly: true },
      );
      return;
    }
    const ak = normalizeKey(abKey);
    const rec = ABILITIES_DB[ak];
    if (!rec) {
      return;
    }
    const [nm, desc] = rec;
    let bearers = _AB_BEARERS_CACHE[ak];
    if (!bearers) {
      const seenSp = new Set<number>();
      bearers = [];
      for (const p of DEX_IDX) {
        const abs = p.ab || [];
        const idx = abs.findIndex((a) => normalizeKey(a) === ak);
        if (idx === -1) {
          continue;
        }
        const isCosmForm = /\(Form\s*\d+\)$/i.test(p.n);
        if (isCosmForm && seenSp.has(p.d)) {
          continue;
        }
        seenSp.add(p.d);
        const isHa = !p.m && idx === 2 && abs[2] !== abs[0] && abs[2] !== abs[1];
        bearers.push([p, isHa]);
      }
      _AB_BEARERS_CACHE[ak] = bearers;
    }
    const stdCnt = bearers.filter(([, isHa]) => !isHa).length;
    const haCnt = bearers.filter(([, isHa]) => isHa).length;
    const showFilterTabs = stdCnt > 0 && haCnt > 0;
    const tiles: TileRow[] = bearers.map(([p, isHa]) => ({
      p,
      tab: isHa ? 'ha' : 'std',
      badge: isHa
        ? '<span class="gm-ha-tag shrink-0 ml-auto font-mono text-[9.5px] font-semibold py-0.5 px-1.5 rounded-[4px] bg-[var(--background)] text-[var(--violet-fg)] border border-border">HA</span>'
        : '',
    }));
    const abLeft = showFilterTabs
      ? `<div class="gm-seg-bar" role="tablist">` +
        `<button type="button" class="gm-seg-btn active" role="tab" aria-selected="true" onclick="_gmSwitchCompTab(this,'all')">All <span>${bearers.length}</span></button>` +
        `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'std')">Standard <span>${stdCnt}</span></button>` +
        `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'ha')">Hidden <span>${haCnt}</span></button>` +
        `</div>`
      : `<div class="gm-sec-ttl">Pokémon with ${esc(nm)} <span class="gm-sec-cnt inline-flex items-center justify-center min-w-5 h-4.5 py-0 px-1.5 rounded-[4px] font-mono text-[10px] font-bold bg-[var(--background)] border border-border text-muted-foreground tabular-nums">${bearers.length}</span></div>`;
    const listSec =
      bearers.length > 0
        ? `<div class="gm-comp-sec" data-active-tab="all">` +
          `<div class="gm-comp-toolbar flex items-center justify-between gap-2.5 flex-wrap shrink-0 px-5 bg-[var(--card)] border-b border-border min-h-[38px]">${abLeft}${
            bearers.length >= 6
              ? `<input type="search" class="gm-search-inp" placeholder="Filter Pokémon…" oninput="_gmFilterList(this)" aria-label="Filter Pokémon with ability">`
              : ''
          }</div>` +
          `<div class="sc-shell gm-list-shell gm-list-clean"><div class="gm-list-scroll sc-mask-y"><div class="gm-mon-grid">${firstTiles(tiles, 'all')}<div class="gm-empty-state" hidden>No matching Pokémon found.</div></div></div></div>` +
          `</div>`
        : `<div class="gm-empty-box m-4 py-5 px-4 rounded-[6px] border border-dashed border-border bg-[var(--card)] text-[12px] text-muted-foreground text-center">No Pokémon currently carry this Ability.</div>`;
    const body =
      `<div class="gm-comp-card gm-ab-hero">` +
      `<p class="gm-effect-txt">${esc(desc || 'Pokémon Ability.')}</p></div>${listSec}`;
    ctx.modalShell.showGuideModal('ABILITY DIRECTORY', nm, body, { t: 'ab', k: ak }, 'ab', restoreScroll);
    const gmNav = document.querySelector('#guide-modal #gm-nav');
    if (isHtmlElement(gmNav)) {
      gmNav.innerHTML = '';
      gmNav.classList.remove('has-nav');
    }
    const gmShell = document.querySelector<HTMLElement>('#guide-modal .gm-shell');
    if (gmShell && document.activeElement && document.activeElement !== gmShell) {
      gmShell.focus({ preventScroll: true });
    }
    bindTileGrid(tiles);
  }

  // Global Click Delegation: click ANY Pokémon, Trainer Mon, Item, Move, or Ability anywhere in the guide!

  return {
    jumpToTrainerInGuide,
    switchTrainerModalDiff,
    upgradeEncounterMoves,
    openTrainerModal,
    gmFilterList: _gmFilterList,
    gmSwitchCompTab: _gmSwitchCompTab,
    openItemModal,
    openMoveModal,
    openAbilityModal,
  };
}
