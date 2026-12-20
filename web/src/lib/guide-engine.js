import { createGuidePages } from './guide-pages';
import guideHeights from './guide-heights.json';
import { casteliaGymRoute } from './castelia-gym';
import { canonicalTrainerId, trainerLevel, trainerStages } from './level-caps-data';
import { t } from './i18n';
import { scrollBehavior } from './guide-motion';
import { Effect, Fiber } from 'effect';
import { load, optional, parallel, prefetch } from './tasks';
// Core Guide Runtime Engine (Hydration, 3D Atlas, Modals, Tracker, Difficulty, Season, Journey Spy)
// Extracted into a clean ES module orchestrated by Svelte 5 (App.svelte + components/*).
import { placeMarkers } from './atlas-layout';
import { warpAngle, warpLabel } from './warp-label';
import { encounterHint, upgradeStaticRoutes } from './atlas-statics';
import {
  encounterStatRange,
  staticChoices,
  staticGuideAnchor,
  staticLocation,
  movesAtLevel,
} from './static-encounters';
import { giftRowTarget, giftTargets } from './atlas-gifts';
import {
  addGrottoLinks,
  grottoMapTarget,
  openWhereMapTarget,
  parseWhereMapAttr,
  resolveWhereMapTarget,
  upgradeWhereMapLinks,
  whereMapAttr,
} from './where-map';
import {
  TYPES,
  TCOL,
  CAT_LBL,
  TYPE_EFF,
  GYM_BADGES,
  TRK_TOTALS_INIT,
  REF_SEC_SET,
  MON_IMG,
  TR_SPR_IMG,
  ITEM_ICONS,
  getMapImg,
  getShinyImg,
  isSpritePackReady,
  isShinyPackReady,
  loadSpritePack,
  ensureSpritePackLoaded,
  ensureShinyPackLoaded,
  getMapLqip,
  ensureMapLqipLoaded,
  preloadMapImg,
  replaceUiEmojis,
  replaceUiEmojisInNode,
  hasRomAnimation,
  loadRomAnimation,
  resolveAnimatedSpriteUrl,
  trkKeyForTid,
  esc,
  tpill,
  catImg,
} from './assets';
import {
  MAPS_META,
  MOVES,
  TM_STD,
  TM_EXT,
  ITEMS_DB,
  ABILITIES_DB,
  EVO_EDGES,
  EVO_PARENTS,
  DEX,
  DEX_IDX,
  DEX_BY_I,
  DEX_BY_NAME,
  DEX_BY_DEXNUM,
  PF_DATA,
  coreReady,
  dexIdxReady,
  dexReady,
  trMonsReady,
  loadCore,
  loadDexIndex,
  loadDex,
  loadTrMons,
  ensureCoreLoaded,
  ensureDexIndexLoaded,
  ensureDexLoaded,
  ensureTrMonsLoaded,
  ensureIdMapLoaded,
  getIdMapSync,
  getTrainers,
  getTrainerMons,
  getBossByPidx,
  getCachedSectionChunkSync,
  getCachedBlockPackSync,
  fetchSectionChunk,
  prefetchSectionChunk,
  fetchBlockPack,
  prefetchBlockPack,
  setPackEvictHandler,
  onDexIdxReady,
  onDexReady,
} from './data';
import {
  computeRetryDelayMs,
  scrollSettleDelayMs,
  SLOW_SCROLL_SETTLE_MS,
  shouldAutoReloadForStaleAsset,
  shouldEnterFastScroll,
  shouldExitFastScroll,
  shouldFlushOnScrollProgress,
} from './lazy-recovery';
import { TRK, saveTrk, isTrk, savePref, appState, showGuideToast, hideGuideToast } from './state.svelte';
import { saveTrkPct, getSavedTrkPct } from './boot-sync';
import {
  ensureTutorsLoaded,
  ensureWildHeldLoaded,
  loadTutors,
  getTutorsSync,
  loadWildHeld,
  getWildHeldSync,
} from './extras-data';
import {
  REF_PAGE_BY_ID,
  TOOL_PAGE_BY_ID,
  isRefSubAnchor,
  isToolAnchor,
  resolveRefPageId,
  resolveToolPageId,
} from './page-routes';
import { registerRouteHandler } from './route-bridge';
import { migrateLegacyHashIfNeeded, routeFromViewTarget, routeToViewTarget, writeRoute } from './router';
import { resolveDexSpecialAnchor, resolveGrottoAnchor, resolveMartAnchor, resolveTmAnchor } from './specific-anchors';
import {
  buildSectionSkeletonHtml,
  buildVBlockSkeletonHtml,
  captureVBlockSpec,
  inferVBlockSpec,
} from './guide-skeletons';
import {
  STAT_LABELS,
  getFormatMeta,
  cleanTrainerName,
  cleanTrainerRole,
  findTrainerBadge,
  resolveDifficultyTid,
  formatNatureHint,
  computeTeamScouting,
  speedNotes,
} from './trainer-dossier';
import { findNatureId, getNatureMultipliers } from './damage-calc';
import {
  STICKY_SCROLL_GAP as _STICKY_SCROLL_GAP,
  STK_CARD_HDR_SEL as _STK_CARD_HDR_SEL,
  computeStickyHeaderOffset,
} from './sticky-scroll';
import { canModalScrollInDirection, isBodyScrollLocked, lockBodyScroll, unlockBodyScroll } from './modal-scroll';
import { showGuideDialog } from './guide-dialog';
import { dismissDialog, presentDialog } from './native-dialog';
import { computeTopMenuPosition } from './topbar-dropdown';

const encounterIndex = __GUIDE_ENCOUNTERS__;

const trainerProgress = new Map();
function getScaledMon(tm, diffOverride, stage = trainerProgress.get(canonicalTrainerId(Number(tm?.tid)))) {
  if (!tm) {
    return tm;
  }
  const d =
    diffOverride === 'easy' || diffOverride === 'normal' || diffOverride === 'challenge'
      ? diffOverride
      : document.documentElement.dataset.diff;
  const mult = d === 'challenge' ? 1 : d === 'easy' ? -1 : 0;
  const dIdx = d === 'challenge' ? 2 : d === 'easy' ? 0 : 1;
  const dd = tm.dd || 0;
  const effLv = trainerLevel(Number(tm.tid), tm.lv || 1, dd, d, stage);
  const tr3 = tm.tr3?.[dIdx];
  if (!tr3 && effLv === tm.lv && !tm.challenge) {
    return tm;
  }
  const bs = tm.bs || [0, 0, 0, 0, 0, 0];
  const nat = tr3 ? tr3[0] : tm.nat;
  const pi = tr3 ? tr3[1] : tm.pi;
  const mi = tr3 ? tr3[2] : tm.mi;
  const iv = tr3 ? tr3[3] : tm.iv || [0, 0, 0, 0, 0, 0];
  const ev = tr3 ? tr3[4] : tm.ev || [0, 0, 0, 0, 0, 0];
  const st = [];
  for (let i = 0; i < 6; i++) {
    let v;
    if (i === 0) {
      v = bs[0] === 1 ? 1 : Math.floor(((2 * bs[0] + iv[0] + Math.floor(ev[0] / 4)) * effLv) / 100) + effLv + 10;
    } else {
      v = Math.floor(((2 * bs[i] + iv[i] + Math.floor(ev[i] / 4)) * effLv) / 100) + 5;
      if (i === pi) {
        v = Math.floor((v * 110) / 100);
      } else if (i === mi) {
        v = Math.floor((v * 90) / 100);
      }
    }
    st.push(v);
  }
  const scaledMd = tm.md
    ? String(tm.md).replaceAll(
        /\b(Ace\s+Lv\s+)(\d+)\b/gi,
        (_, pre, n) => pre + trainerLevel(Number(tm.tid), Number.parseInt(n, 10), dd, d, stage),
      )
    : tm.md;
  return Object.assign({}, tm, dIdx === 2 ? tm.challenge : undefined, {
    lv: effLv,
    baseLv: tm.lv,
    lvDelta: effLv - tm.lv,
    md: scaledMd,
    st,
    nat,
    pi,
    mi,
    iv,
    ev,
  });
}
function renderBattleMove(mid, mv, types, compact = false) {
  if (!mv) {
    return '';
  }
  const isVar = mv[3] === 1;
  const bp = mv[3] > 1 ? mv[3] : isVar ? 'Var' : ' - ';
  const bpCls = isVar ? ' is-var' : mv[3] <= 0 ? ' is-dash' : '';
  const acc = mv[4] >= 1 && mv[4] <= 100 ? `${mv[4]}%` : ' - ';
  const accCls = acc === ' - ' ? ' is-dash' : mv[4] < 95 ? ' is-risky' : '';
  const isStab = mv[2] !== 0 && types.includes(mv[1]);
  const stabTag = isStab
    ? '<span class="trm-stab text-[8px] font-black tracking-[.04em] leading-[1.3] py-0 px-1 rounded-[4px] shrink-0 bg-amber-100 text-amber-800 [border:1px_solid_#f59e0b]" title="1.5× Same-Type Attack Bonus">STAB</span>'
    : '';
  const priority = Number(mv[9] ?? 0);
  const rank = priority > 0 ? `+${priority}` : String(priority);
  const priorityTag = priority
    ? ` <small class="font-bold tabular-nums" title="Move priority ${rank}" aria-label="Priority ${rank}">${rank}</small>`
    : '';
  const mvTip = `${mv[0]} · Priority ${rank} · ${TYPES[mv[1]] || ''} ${CAT_LBL[mv[2]] || ''} · BP ${bp} · Acc ${acc} · PP ${mv[5] || ' - '}${mv[6] ? `\n${mv[6]}` : ''}`;
  if (compact) {
    return `<button type="button" data-move-link="${Number(mid)}" title="${esc(mvTip)}">${tpill(mv[1])}${catImg(mv[2])}<span>${esc(mv[0])}${priorityTag}</span></button>`;
  }
  return `<div class="trm-mv" role="button" tabindex="0" data-move-link="${mid}" title="${esc(mvTip)}">${tpill(mv[1])}<span class="trm-mv-nm inline-flex items-center gap-[5px] min-w-0 font-bold text-slate-900"><span class="trm-mv-txt">${esc(mv[0])}</span>${priorityTag}${stabTag}</span>${catImg(mv[2])}<span class="trm-mv-bp${bpCls}">${bp}</span><span class="trm-mv-acc${accCls}">${acc}</span></div>`;
}

/**
 * @param {readonly import('./types').BattleCard[]} mons - Team in battle order.
 * @param {Readonly<{monDefenses: readonly Readonly<{weakAll:readonly Readonly<{ti:number;mult:number}>[]}>[]}>} scouting - Defensive matchups.
 * @param {Readonly<{compact?:boolean;highlightTmk?:string;activeDiff?:string;fmtMeta:Readonly<ReturnType<typeof getFormatMeta>>}>} options - Selected mode and highlight.
 * @returns {string} Pokémon cards in team order.
 */
function renderTeamCards(mons, scouting, { highlightTmk, activeDiff, fmtMeta, compact = false }) {
  const _trCalcSvg =
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="14.5 17.5 3 6 3 3 6 3 17.5 14.5"/><line x1="13" y1="19" x2="19" y2="13"/><line x1="16" y1="16" x2="20" y2="20"/><line x1="19" y1="21" x2="21" y2="19"/><polyline points="14.5 6.5 18 3 21 3 21 6 17.5 9.5"/><line x1="5" y1="14" x2="9" y2="18"/><line x1="7" y1="17" x2="4" y2="20"/><line x1="3" y1="19" x2="5" y2="21"/></svg>';
  const tailwind = mons.some(({ tm }) => tm.mvs?.includes(366));
  const trickRoom = mons.some(({ tm }) => tm.mvs?.includes(433));
  const stickyWeb = mons.some(({ tm }) => tm.mvs?.includes(564));
  const spanAceCard = mons.length >= 3 && mons.length % 2 === 1;

  return mons
    .map(({ k, tm, p }, idx) => {
      if (!p) {
        return '';
      }
      const cautions = [];
      if (tm.mvs?.some((id) => [78, 86, 137, 609].includes(id))) cautions.push('Paralysis can halve Speed');
      if (['double', 'triple', 'multi'].includes(fmtMeta.key) && tm.mvs?.some((id) => [57, 89, 435].includes(id))) {
        cautions.push('Spread damage can hit adjacent allies');
      }
      const isHi = Boolean(highlightTmk && k === highlightTmk);
      const isAce = mons.length > 1 && idx === mons.length - 1;
      const isSpanAce = isAce && spanAceCard;
      const spr =
        (tm.sh ? getShinyImg(p.s) || MON_IMG[p.s] : MON_IMG[p.s]) ||
        'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
      const monTint = p.t && p.t.length > 0 && TCOL[p.t[0]] ? TCOL[p.t[0]] : fmtMeta.accent;
      const abKey = (tm.ab || '').toLowerCase().replaceAll(/[^a-z0-9]/g, '');
      const itKey = (tm.it || '').toLowerCase().replaceAll(/[^a-z0-9]/g, '');
      const abRec = abKey ? ABILITIES_DB[abKey] : null;
      const itRec = itKey ? ITEMS_DB[itKey] : null;
      const abTip = abRec?.[1] ? `${tm.ab}  -  ${abRec[1]}` : `View Ability: ${tm.ab || ''}`;
      const itTip = itRec?.[3] ? `${tm.it}  -  ${itRec[3]}` : `View Held Item: ${tm.it || ''}`;
      const isMegaStone = Boolean(tm.it && (tm.mg || /(?:ite|ite\s+[xy])$/i.test(tm.it)));
      const itIc =
        itKey && ITEM_ICONS[itKey]
          ? `<img class="trm-item-ic w-[15px] h-[15px] [image-rendering:pixelated] shrink-0" src="${ITEM_ICONS[itKey]}" width="16" height="16" alt="">`
          : tm.it
            ? `<svg class="ui-ic trm-item-svg ${isMegaStone ? 'is-mega' : ''}" aria-hidden="true"><use href="#ic-${isMegaStone ? 'mega' : 'bag'}"/></svg>`
            : '';
      const abSlot = tm.ab
        ? `<div class="trm-slot is-link" data-ab-link="${esc(abKey)}" title="${esc(abTip)}"><span class="trm-slot-lbl text-[8px] font-black uppercase tracking-[.07em] text-slate-500 leading-[1]">Ability</span><span class="trm-slot-val"><span class="trm-slot-txt whitespace-nowrap overflow-hidden text-ellipsis min-w-0 flex-1 [transition:color_.12s]">${esc(tm.ab)}</span><span class="trm-slot-chev" aria-hidden="true">›</span></span></div>`
        : `<div class="trm-slot"><span class="trm-slot-lbl text-[8px] font-black uppercase tracking-[.07em] text-slate-500 leading-[1]">Ability</span><span class="trm-slot-val is-none"> - </span></div>`;
      const itSlot = tm.it
        ? `<div class="trm-slot is-link" data-item-link="${esc(itKey)}" title="${esc(itTip)}"><span class="trm-slot-lbl text-[8px] font-black uppercase tracking-[.07em] text-slate-500 leading-[1]">Held Item</span><span class="trm-slot-val">${itIc}<span class="trm-slot-txt whitespace-nowrap overflow-hidden text-ellipsis min-w-0 flex-1 [transition:color_.12s]">${esc(tm.it)}</span><span class="trm-slot-chev" aria-hidden="true">›</span></span></div>`
        : `<div class="trm-slot"><span class="trm-slot-lbl text-[8px] font-black uppercase tracking-[.07em] text-slate-500 leading-[1]">Held Item</span><span class="trm-slot-val is-none">None</span></div>`;

      const lvDelta = Number(tm.lvDelta || 0);
      const lvCls = lvDelta > 0 ? ' is-up' : lvDelta < 0 ? ' is-dn' : '';
      const lvTitle =
        lvDelta === 0
          ? `Level ${tm.lv}`
          : `Base Lv ${tm.baseLv} (${lvDelta > 0 ? '+' : ''}${lvDelta} Lv with current settings)`;

      const aceTag =
        isAce && tm.mg
          ? '<span class="trm-badge trm-badge-mega"><svg class="ui-ic" aria-hidden="true"><use href="#ic-mega"/></svg>Mega Ace</span>'
          : isAce
            ? '<span class="trm-badge trm-badge-ace">★ Ace</span>'
            : tm.mg
              ? '<span class="trm-badge trm-badge-mega"><svg class="ui-ic" aria-hidden="true"><use href="#ic-mega"/></svg>Mega</span>'
              : '';
      const shTag = tm.sh
        ? '<span class="trm-badge trm-badge-shiny" title="Guaranteed Shiny in battle!">✨ Shiny</span>'
        : '';
      const hiTag = isHi ? '<span class="trm-badge trm-badge-hi">Viewing</span>' : '';
      const natHint = formatNatureHint(tm.nat, tm.pi, tm.mi);
      const natHtml =
        tm.kind === 'static'
          ? 'Random nature'
          : natHint.boost
            ? `<span class="trm-nat" title="${esc(natHint.name)} Nature (${esc(natHint.summary)})"><b>${esc(natHint.name)}</b> <span class="trm-nat-mod inline-flex items-center gap-[3px] text-[9.5px] font-extrabold"><em class="is-up">+${natHint.boost}</em><em class="is-dn">−${natHint.drop}</em></span></span>`
            : `<span class="trm-nat" title="${esc(natHint.name)} Nature (Neutral)"><b>${esc(natHint.name)}</b></span>`;

      const statsHtml =
        !compact && Array.isArray(tm.st) && tm.st.length >= 6
          ? `<div class="trm-stats grid grid-cols-[repeat(6,_minmax(0,_1fr))] gap-px bg-slate-200 [border:1px_solid_#e2e8f0] rounded-[8px] overflow-hidden tabular-nums" aria-label="Battle Stats">${STAT_LABELS.map(
              (lbl, si) => {
                const val = tm.st[si] ?? ' - ';
                const bs = (tm.bs && tm.bs[si]) || (p.st && p.st[si]) || 0;
                const iv = tm.kind === 'static' ? '0–31' : (tm.iv?.[si] ?? 0);
                const ev = (tm.ev && tm.ev[si]) || 0;
                const isP = si === tm.pi;
                const isM = si === tm.mi;
                const cls = isP ? ' is-plus' : isM ? ' is-minus' : '';
                const arrow = isP ? '▲' : isM ? '▼' : '';
                const evHtml = `<span class="trm-st-ev${ev > 0 ? '' : ' is-empty'}"${ev > 0 ? '' : ' aria-hidden="true"'}>${ev > 0 ? `+${ev}` : '&nbsp;'}</span>`;
                return (
                  `<div class="trm-st-cell${cls}" title="${lbl}: ${val} (Base ${bs} · IV ${iv} · EV ${ev})">` +
                  `<span class="trm-st-lbl text-[8px] font-extrabold uppercase tracking-[.04em] text-slate-500">${lbl}${arrow}</span>` +
                  `<span class="trm-st-val${tm.kind === 'static' ? ' text-[10px]! tracking-tight' : ''}">${val}</span>${
                    evHtml
                  }</div>`
                );
              },
            ).join('')}</div>`
          : '';

      const mvHtml = (tm.mvs || []).map((mid) => renderBattleMove(mid, MOVES[mid], p.t, compact)).join('');

      const monDef = scouting.monDefenses[idx];
      const weakHtml =
        monDef && monDef.weakAll.length > 0
          ? `<div class="trm-card-wk mt-auto pt-1.5 [border-top:1px_solid_#f1f5f9] flex items-center gap-1.5 min-w-0"><span class="trm-wk-k">Weak</span><div class="trm-wk-list flex items-center gap-1 flex-wrap min-w-0">${monDef.weakAll
              .map(
                (w) =>
                  `<span class="trm-wk-chip${w.mult >= 3.5 ? ' is-4x' : ''}" title="${esc(TYPES[w.ti])}: ${w.mult}× damage taken">${tpill(w.ti)}${w.mult >= 3.5 ? '<b>4×</b>' : ''}</span>`,
              )
              .join('')}</div></div>`
          : `<div class="trm-card-wk mt-auto pt-1.5 [border-top:1px_solid_#f1f5f9] flex items-center gap-1.5 min-w-0"><span class="trm-wk-k">Weak</span><span class="trm-wk-none text-[10px] font-bold text-emerald-600">No direct weaknesses</span></div>`;

      const slotBadge =
        tm.kind === 'static'
          ? ''
          : `<span class="trm-slot-num absolute top-0 left-0 z-1 py-0.5 px-[4.5px] [border-bottom-right-radius:6px] [background:rgba(241,245,249,.9)] [border-right:1px_solid_#dbe2ec] [border-bottom:1px_solid_#dbe2ec] text-[7px] font-black tracking-[.04em] leading-[1] text-slate-600 tabular-nums" title="${idx === 0 && mons.length > 1 ? 'Lead Pokémon' : isAce ? 'Ace Pokémon' : `Team Slot #${idx + 1}`}">${idx === 0 && mons.length > 1 ? 'LEAD' : `#${idx + 1}`}</span>`;

      const ability =
        compact && tm.ab
          ? `<button type="button" data-ab-link="${abKey}" title="${esc(abTip)}"><svg class="ui-ic size-3" aria-hidden="true"><use href="#ic-dna"/></svg>${esc(tm.ab)}</button>`
          : '';
      const item =
        compact && tm.it
          ? `<button type="button" data-item-link="${itKey}" title="${esc(itTip)}">${itIc}${esc(tm.it)}</button>`
          : '';
      const identityBlock =
        `<div class="trm-card-top flex items-center gap-2.5 min-w-0">` +
        `<div class="trm-mon-ped" style="--mon-tcol:${monTint}">${slotBadge}<img class="trm-mon-spr" src="${spr}" width="52" height="52" alt="${esc(p.n)}"></div>` +
        `<div class="trm-mon-info flex-1 min-w-0 flex flex-col gap-1">` +
        `<div class="trm-mon-nm"><span class="trm-mon-name whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(p.n)}</span><span class="trm-lv-pill${lvCls}" title="${esc(lvTitle)}">Lv&nbsp;${tm.lv}</span>${aceTag}${shTag}${hiTag}</div>` +
        `<div class="trm-mon-sub flex items-center gap-[5px] flex-wrap text-[10.5px] text-slate-600 font-semibold leading-[1.2]"><span class="trm-mon-types">${p.t.map(tpill).join('')}</span>${tm.kind === 'static' ? '' : `<span class="tabular-nums">${esc([speedNotes(tm, stickyWeb, tailwind, trickRoom), ...cautions].join(' · '))}</span>`}${compact ? ability + item : `<span class="trm-sub-dot w-[3px] h-[3px] rounded-[50%] bg-slate-300 shrink-0" aria-hidden="true"></span><span class="trm-bst whitespace-nowrap tabular-nums">BST <b>${p.st[6]}</b></span><span class="trm-sub-dot w-[3px] h-[3px] rounded-[50%] bg-slate-300 shrink-0" aria-hidden="true"></span>${natHtml}`}</div>` +
        `</div>${
          compact
            ? `<button type="button" class="trm-open" data-trmon="${esc(k)}" data-card-mode="${esc(activeDiff)}" aria-haspopup="dialog" aria-label="View ${esc(p.n)} at level ${tm.lv}"><i class="icon-[lucide--chevron-right] size-4" aria-hidden="true"></i></button>`
            : tm.kind === 'static'
              ? `<button type="button" class="trm-calc-btn" aria-haspopup="dialog" aria-label="View ${esc(p.n)} at level ${tm.lv}" ><i class="icon-[lucide--chevron-right] size-4" aria-hidden="true"></i><span>Details</span></button>`
              : `<button type="button" class="trm-calc-btn" onclick="event.stopPropagation();calcLoadTrainerMon('${esc(k)}')" title="Load ${esc(p.n)} into the Damage Calculator" aria-label="Load ${esc(p.n)} into the Damage Calculator">${_trCalcSvg}<span>Calc</span></button>`
        }</div>`;

      if (compact) {
        return `<div class="trm-card trm-compact${isAce ? ' trm-card-ace' : ''}${tm.sh ? ' shiny-card' : ''}">${identityBlock}<div class="trm-moves">${mvHtml}</div></div>`;
      }

      if (isSpanAce) {
        return (
          `<div class="trm-card trm-card-ace trm-card-span${isHi ? ' trm-card-hi' : ''}${tm.sh ? ' shiny-card' : ''}" data-trmon="${esc(k)}" data-card-mode="${esc(activeDiff)}">` +
          `<div class="trm-span-left">${identityBlock}${statsHtml}<div class="trm-loadout grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-px bg-slate-200 [border:1px_solid_#e2e8f0] rounded-[8px] overflow-hidden">${abSlot}${itSlot}</div>${weakHtml}</div>` +
          `<div class="trm-span-right justify-start gap-1.5"><div class="trm-mv-hdr grid grid-cols-[minmax(0,_1fr)_28px_34px_36px] gap-[7px] py-0 px-[9px] text-[9px] font-black uppercase tracking-[.07em] text-slate-500"><span>Moveset</span><span>Cat</span><span>Pwr</span><span>Acc</span></div><div class="trm-mvs flex flex-col [border:1px_solid_#e2e8f0] rounded-[8px] overflow-hidden bg-white">${mvHtml}</div></div>` +
          `</div>`
        );
      }

      return (
        `<div class="trm-card${isAce ? ' trm-card-ace' : ''}${isHi ? ' trm-card-hi' : ''}${tm.sh ? ' shiny-card' : ''}" ${tm.kind === 'static' ? tm.action : `data-trmon="${esc(k)}" data-card-mode="${esc(activeDiff)}"`}>${
          tm.kind === 'static' ? `<div class="text-xs font-bold text-muted-foreground">${esc(tm.location)}</div>` : ''
        }${identityBlock}${
          statsHtml
        }<div class="trm-loadout grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-px bg-slate-200 [border:1px_solid_#e2e8f0] rounded-[8px] overflow-hidden">${abSlot}${itSlot}</div>` +
        `<div class="trm-mvs flex flex-col [border:1px_solid_#e2e8f0] rounded-[8px] overflow-hidden bg-white">${mvHtml}</div>${
          weakHtml
        }</div>`
      );
    })
    .join('');
}

// Team cards and Mega Stone previews only need stats, types and the sprite key.
function summaryFor(id) {
  return DEX_BY_I[id] ?? DEX_IDX.find((entry) => entry.i === Number(id));
}

function trainerParty(tr, mode) {
  const all = getTrainerMons();
  return (tr.k || [])
    .filter((k) => all[k])
    .map((k) => ({ k, tm: getScaledMon(all[k], mode), p: summaryFor(all[k].i) }));
}

/**
 * Render guide cards after loading the trainer roster, dex index and sprites.
 * @param {number} id Trainer ID.
 * @param {'normal'|'challenge'|'easy'} mode Difficulty to preview.
 * @param {{compact?:boolean}} options Card density.
 */
export function renderTrainerCards(id, mode, { compact = false } = {}) {
  const tr = getTrainers()[id];
  if (!tr) return '';
  const mons = trainerParty(tr, mode);
  return renderTeamCards(mons, computeTeamScouting(mons, TYPES, TYPE_EFF, false), {
    compact,
    activeDiff: mode,
    fmtMeta: getFormatMeta(tr.f),
  });
}

let _profileLoader = async () => {};
export function setProfileLoader(fn) {
  _profileLoader = fn;
}
async function ensureProfileLoaded() {
  return _profileLoader();
}

let _patcherLoader = async () => {};
export function setPatcherLoader(fn) {
  _patcherLoader = fn;
}
async function ensurePatcherLoaded() {
  return _patcherLoader();
}

let _methodologyLoader = async () => {};
export function setMethodologyLoader(fn) {
  _methodologyLoader = fn;
}
async function ensureMethodologyLoaded() {
  return _methodologyLoader();
}
let _creditsLoader = async () => {};
export function setCreditsLoader(fn) {
  _creditsLoader = fn;
}
async function ensureCreditsLoaded() {
  return _creditsLoader();
}

// Shared keyboard semantics for actions in generated chapter fragments.
function enableKeyboardAction(element) {
  element.setAttribute('role', 'button');
  element.tabIndex = 0;
  element.dataset.keyboardAction = '';
}

let _engineMounted = false;
export function mountGuideEngine() {
  if (_engineMounted) {
    return;
  }
  _engineMounted = true;
  let guidePages = null;

  // Lazy Viewport Image Hydrator (decodes only sprites/maps near viewport  -  prevents mobile GPU RAM spikes)
  function _clearShimmerWhenReady(el) {
    if (!el?.classList?.contains('img-shimmer')) {
      return;
    }
    const done = () => el.classList.remove('img-shimmer');
    if (el.complete && el.naturalWidth > 0) {
      done();
    } else {
      el.addEventListener('load', done, { once: true });
      el.addEventListener('error', done, { once: true });
    }
  }
  function _hydrateImgEl(el) {
    if (!el || el.dataset.hyd === '1') {
      return;
    }
    let u = '';
    let isInRamSprite = false;
    if (el.dataset.mon) {
      const isShiny = el.dataset.monShiny === '1';
      u = (isShiny ? getShinyImg(el.dataset.mon) || MON_IMG[el.dataset.mon] : MON_IMG[el.dataset.mon]) || '';
      isInRamSprite = isShiny ? isShinyPackReady() : isSpritePackReady();
    } else if (el.dataset.map) {
      u = getMapImg(el.dataset.map);
    } else if (el.dataset.trspr) {
      u = TR_SPR_IMG[el.dataset.trspr] || '';
      isInRamSprite = isSpritePackReady();
    } else if (el.dataset.item) {
      u = ITEM_ICONS[el.dataset.item] || '';
      isInRamSprite = isSpritePackReady();
    }
    el.dataset.hyd = '1';
    if (el.dataset.map) {
      const lqip = getMapLqip(el.dataset.map);
      if (lqip) {
        el.style.backgroundImage = `url("${lqip}")`;
        el.style.backgroundSize = 'cover';
        el.style.backgroundPosition = 'center';
        el.classList.remove('img-shimmer');
      }
      if (u) {
        el.src = u;
        const clearBg = () => {
          el.classList.remove('img-shimmer');
          el.style.backgroundImage = '';
        };
        if (el.complete && el.naturalWidth > 0) {
          clearBg();
        } else {
          el.addEventListener('load', clearBg, { once: true });
          el.addEventListener('error', clearBg, { once: true });
        }
      } else {
        el.classList.remove('img-shimmer');
      }
      const vp = el.closest?.('.atlas-viewport');
      // The generated aspect ratio already reserves the final map size.
      // Place pins in the first resize delivery before paint, even when
      // the full-resolution map is still decoding.
      if (vp) atlasObserver.observe(vp);
      return;
    }
    if (u) {
      if (isInRamSprite) {
        // In-memory blob: URL  -  decode asynchronously off the main thread so mounting
        // Heavy cards never stalls compositor tile rasterization during fast scrolling.
        el.decoding = 'async';
        el.removeAttribute('loading');
        el.classList.remove('img-shimmer');
        el.src = u;
      } else {
        el.decoding = 'async';
        el.src = u;
        _clearShimmerWhenReady(el);
      }
    } else {
      el.classList.remove('img-shimmer');
    }
  }

  const _DATA_MAP_RE = /data-map="([^"]+)"/g;
  function _preloadMapsInHtml(htmlStr) {
    if (!htmlStr || htmlStr.indexOf('data-map="') < 0) {
      return;
    }
    _DATA_MAP_RE.lastIndex = 0;
    let m;
    while ((m = _DATA_MAP_RE.exec(htmlStr)) !== null) {
      preloadMapImg(m[1]);
    }
  }
  function _preloadUpcomingMaps(secId, idx) {
    const maps = guideMaps[secId];
    if (maps) {
      const direction = _scrollDir || 1;
      const order = guideOrder[secId];
      const position = order.indexOf(idx);
      for (const offset of [-direction, direction, direction * 2]) {
        const neighbor = order[position + offset];
        if (neighbor !== undefined) warmArtwork(secId, neighbor);
      }
      return;
    }
    const list = _sectionBlocks[secId];
    if (!list) return;
    if (list[idx + 1]) {
      _preloadMapsInHtml(list[idx + 1]);
    }
    if (list[idx + 2]) {
      _preloadMapsInHtml(list[idx + 2]);
    }
    if (idx > 0 && list[idx - 1]) {
      _preloadMapsInHtml(list[idx - 1]);
    }
  }
  function _prehydrateFragment(frag) {
    if (!frag) {
      return;
    }
    insertGymLayouts(frag);
    if (typeof _upgradeAtlasChrome === 'function') {
      _upgradeAtlasChrome(frag);
    }
    // Only maps need an early request. The landing pass and image observer
    // resolve sprite blobs for the viewport instead of the entire chapter.
    frag.querySelectorAll('img[data-map]').forEach(_hydrateImgEl);
  }
  let _anchorJumpToken = 0;
  let pendingLandingToken = null;
  let _activeAnchor = null;
  let _suppressAboveAnchor = false;
  let _isAnchorScrolling = false;
  let _isBootHydrating = document.documentElement.dataset.bootHash === '1';
  let _isFastScrolling = false;
  let lastScrollDelta = 0;
  let _scrollDir = 0; // +1 down, -1 up, 0 idle / programmatic jump
  let _scrollVelocity = 0;
  let _lastScrollY = 0;
  let _lastFlushScrollY = window.scrollY || window.pageYOffset || 0;
  let _lastScrollTs = 0;
  let preparedScrollY = null;

  let _scrollSettleTimer = 0;

  const anchorHoldMs = 1400;
  function _finishBootHashReveal() {
    const wasBoot = _isBootHydrating || document.documentElement.dataset.bootHash === '1';
    _isBootHydrating = false;
    if (!wasBoot) {
      return;
    }
    syncHeaderOffsetVar();
    if (typeof syncScrollEdgeFades === 'function') {
      syncScrollEdgeFades(document);
    }
    if (typeof window._refreshJourneyBar === 'function') {
      window._refreshJourneyBar(true);
    }
    delete document.documentElement.dataset.pendingProgress;
    delete document.documentElement.dataset.bootFill;
    delete document.documentElement.dataset.bootSection;
    // A slow reload can spend the entire hold interval laying out the
    // hidden chapter. Start the timer when the landing becomes visible.
    if (_activeAnchor?.isBoot) _activeAnchor.until = performance.now() + anchorHoldMs;
    const root = document.documentElement;
    if (root.classList.contains('[overflow-anchor:none]')) {
      setTimeout(() => root.classList.remove('[overflow-anchor:none]'), anchorHoldMs);
    }
    delete root.dataset.bootHash;
    document.querySelector('#chapter-loading')?.remove();
    requestAnimationFrame(() => {
      _flushVisibleLazy();
      requestAnimationFrame(() => {
        document.documentElement.classList.remove('no-trans');
      });
    });
  }
  function _shouldDeferAbove(rectBottom, anchorCutoff) {
    if (rectBottom > anchorCutoff) {
      return false;
    }
    // A measured slot can differ from the final card by a fraction of a
    // pixel. Keep preceding slots reserved during a deep-link landing.
    // The first scroll input releases the anchor and resumes mounting.
    if (_activeAnchor?.isBoot && _activeAnchor.token === _anchorJumpToken && performance.now() < _activeAnchor.until)
      return true;
    if (appState.view === 'guide' && !_isAnchorScrolling && !_isBootHydrating && !_activeAnchor?.painting) {
      return _scrollDir > 0 && _isFastScrolling;
    }
    return _scrollDir >= 0 || _isFastScrolling;
  }

  function _setFastScrolling(val) {
    const next = Boolean(val);
    if (_isFastScrolling === next) {
      return;
    }
    _isFastScrolling = next;
    document.documentElement.classList.toggle('is-fast-scrolling', next);
  }

  function _findFollowingAnchor(el) {
    let cand = el ? el.nextElementSibling : null;
    while (cand?.getBoundingClientRect().height === 0) {
      cand = cand.nextElementSibling;
    }
    if (!cand && el) {
      let secCand = el.closest?.('section') ? el.closest('section').nextElementSibling : null;
      while (secCand?.getBoundingClientRect().height === 0) {
        secCand = secCand.nextElementSibling;
      }
      cand = secCand;
    }
    return cand || null;
  }

  /** Min drift (px) before an anchor re-pin is allowed  -  avoids post-arrival micro-jumps. */
  const ANCHOR_PIN_EPS = 12;
  /** Larger drift from late image/vblock height changes that still warrants one correction. */
  const ANCHOR_CORRECT_EPS = 48;

  function _pinActiveAnchor() {
    const aa = _activeAnchor;
    if (!aa || aa.token !== _anchorJumpToken || performance.now() > aa.until) {
      _activeAnchor = null;
      return false;
    }
    if (!aa.el || !document.body.contains(aa.el)) {
      return false;
    }
    const desiredY = _computeAnchorY(aa.el, aa.opts);
    const curY = window.scrollY || window.pageYOffset || 0;
    if (Math.abs(desiredY - curY) >= ANCHOR_PIN_EPS) {
      window.scrollTo({ top: desiredY, behavior: 'instant' });
      _lastScrollY = window.scrollY || window.pageYOffset || desiredY;
      _lastScrollTs = performance.now();
      return true;
    }
    return false;
  }

  /** Mount the target's vblock (and nearby predecessors) so the first scrollY is already final. */
  function _stabilizeAnchorTarget(el) {
    if (!el || !el.isConnected) {
      return el;
    }
    const host = el.closest('section.chapter, section.appendix');
    const homeVb = el.closest('.vblock');
    if (homeVb && homeVb.dataset.vbMounted !== '1') {
      _mountVBlock(homeVb, { skipAnchor: true, force: true });
    }
    if (host && homeVb) {
      const ahead = [];
      for (const block of host.querySelectorAll('.vblock')) {
        if (block === homeVb) {
          break;
        }
        if (block.dataset.vbMounted !== '1') {
          ahead.push(block);
        }
      }
      // Warm the two blocks immediately above the target  -  enough to stop the post-land shove.
      for (const block of ahead.slice(-2)) {
        _mountVBlock(block, { skipAnchor: true, force: true });
      }
    }
    hydrateImgsNow(el.closest('.route-spread, .boss-spread, .mb-card, .gift-page, .sd-card, .trm-hero') || el);
    return document.body.contains(el) ? el : document.getElementById(el.id) || el;
  }

  /** Return a corrected scrollY only when the target is clipped or badly drifted. */
  function _anchorCorrectionY(el, opts) {
    if (!el || !el.isConnected) {
      return null;
    }
    const hdr = getStickyHeaderOffset(el);
    const r = el.getBoundingClientRect();
    const curY = window.scrollY || window.pageYOffset || 0;
    const desiredY = _computeAnchorY(el, opts);
    if (r.top < hdr - 8) {
      return desiredY;
    }
    if (Math.abs(desiredY - curY) > ANCHOR_CORRECT_EPS) {
      return desiredY;
    }
    return null;
  }
  const _imgObs =
    'IntersectionObserver' in window
      ? new IntersectionObserver(
          (entries) => {
            if (_isAnchorScrolling) {
              return;
            }

            for (const ent of entries) {
              if (!ent.isIntersecting) {
                continue;
              }
              // This observer only fires on entry to the margin. Skipping an
              // image here can leave it unloaded until the gesture ends.
              const t = ent.target;
              _hydrateImgEl(t);
              _imgObs.unobserve(t);
            }
          },
          { rootMargin: '2400px 0px' },
        )
      : null;

  // During a scrollbar scrub the next frame can be an entire chapter away.
  // Only mount its destination until the movement fits the lookahead window.
  function skippingWindow() {
    return (
      _isFastScrolling && appState.view === 'guide' && Math.abs(lastScrollDelta) >= Math.min(blockMargin, innerHeight)
    );
  }

  function _trackScrollVelocity() {
    const now = performance.now();
    const y = window.scrollY || window.pageYOffset || 0;
    const dySigned = y - _lastScrollY;
    const dy = Math.abs(dySigned);
    const wasSkipping = skippingWindow();
    lastScrollDelta = dySigned;
    if (wasSkipping && !skippingWindow()) _scheduleMountDrain();
    const dt = now - _lastScrollTs;
    const prevDir = _scrollDir;
    const wasFast = _isFastScrolling;
    if (dySigned > 2) {
      _scrollDir = 1;
    } else if (dySigned < -2) {
      _scrollDir = -1;
    }
    if (
      (prevDir !== _scrollDir || (_scrollVelocity === 0 && dy > 2)) &&
      !_activeAnchor &&
      appState.view === 'guide' &&
      !_isBootHydrating &&
      !_isAnchorScrolling
    ) {
      // A slot already inside the observer margin gets no new entry on reversal.
      for (const chapter of document.querySelectorAll('#view-guide > .chapter')) {
        if (guidePages && !chapter.hasAttribute('data-page-active')) continue;
        const r = chapter.getBoundingClientRect();
        if (r.bottom < -blockMargin) continue;
        if (r.top > innerHeight + blockMargin) break;
        if (chapter.classList.contains('lazy-sec')) _enqueueSectionHydrate(chapter);
        else for (const slot of chapterSlots.get(chapter) ?? []) _enqueueVBlockMount(slot);
      }
    }
    let vel = _scrollVelocity;
    if (_lastScrollTs > 0 && dt > 0 && dt < 240) {
      vel = (dy / dt) * 1000; // Px/sec
      _scrollVelocity = vel;
    }
    if (shouldEnterFastScroll(vel, dy)) {
      _scrollVelocity = Math.max(_scrollVelocity, vel, 16_000);
      _setFastScrolling(true);
    } else if (_isFastScrolling && shouldExitFastScroll(vel)) {
      _setFastScrolling(false);
      _scheduleFlushVisibleLazy();
      _schedStickyCardTitles();
      _scheduleMountDrain();
    }
    // Guide observers already track each slot and sprite. Reserve a full
    // recovery sweep for settle instead of forcing layout every 400px.
    if (
      appState.view !== 'guide' &&
      shouldFlushOnScrollProgress(y, _lastFlushScrollY, prevDir, _scrollDir, _isFastScrolling)
    ) {
      _scheduleFlushVisibleLazy();
    }
    _lastScrollY = y;
    _lastScrollTs = now;
    if (_scrollSettleTimer) {
      clearTimeout(_scrollSettleTimer);
    }
    // A scroll event precedes layout and intersection delivery. A jump can
    // cross the entire preload margin between two frames, in either direction.
    viewportRevision++;
    const prepared = preparedScrollY === y;
    preparedScrollY = null;
    if (
      !prepared &&
      (viewportLoading || dy >= Math.min(480, innerHeight / 2)) &&
      !_isBootHydrating &&
      !_isAnchorScrolling &&
      appState.view === 'guide'
    ) {
      coverCurrentViewport();
    }
    const settleMs = scrollSettleDelayMs(wasFast || _isFastScrolling);
    _scrollSettleTimer = setTimeout(() => {
      wheelOrigin = null;
      coverCurrentViewport();
      _schedEvictVBlocks();
      _scrollVelocity = 0;
      _setFastScrolling(false);
      // Always run a lightweight visible sweep on scroll settle so edge-triggered
      // IntersectionObserver skips (e.g. upward scroll into a deferred/evicted block)
      // Can never leave a visible skeleton stuck on screen.
      _scheduleFlushVisibleLazy();
      _schedStickyCardTitles();
      _scheduleMountDrain();
      if (window._refreshJourneyBar) {
        window._refreshJourneyBar();
      }
    }, settleMs);
  }
  window.addEventListener('scroll', _trackScrollVelocity, { passive: true });
  ['pointerdown', 'touchstart'].forEach((ev) => {
    window.addEventListener(
      ev,
      () => {
        if (_isFastScrolling) {
          _scrollVelocity = 0;
          _setFastScrolling(false);
          _scheduleFlushVisibleLazy();
          _schedStickyCardTitles();
        }
      },
      { passive: true },
    );
  });
  window.addEventListener(
    'resize',
    () => {
      _scheduleFlushVisibleLazy();
    },
    { passive: true },
  );
  window.addEventListener(
    'orientationchange',
    () => {
      _scheduleFlushVisibleLazy();
    },
    { passive: true },
  );
  window.addEventListener('pageshow', () => {
    _scrollVelocity = 0;
    _setFastScrolling(false);
    _isAnchorScrolling = false;
    if (_isBootHydrating && document.documentElement.dataset.bootHash !== '1') {
      _finishBootHashReveal();
    }
    _scheduleFlushVisibleLazy();
  });
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState !== 'visible') {
      return;
    }
    _scrollVelocity = 0;
    _setFastScrolling(false);
    _isAnchorScrolling = false;
    if (_isBootHydrating && document.documentElement.dataset.bootHash !== '1') {
      _finishBootHashReveal();
    }
    document.querySelectorAll('.vblock[data-vb-retry], section.lazy-sec[data-chunk-retry]').forEach((el) => {
      delete el.dataset.vbRetry;
      delete el.dataset.chunkRetry;
    });
    _scheduleFlushVisibleLazy();
  });
  window.addEventListener('online', () => {
    document.querySelectorAll('.vblock[data-vb-retry], section.lazy-sec[data-chunk-retry]').forEach((el) => {
      delete el.dataset.vbRetry;
      delete el.dataset.chunkRetry;
    });
    _scheduleFlushVisibleLazy();
  });

  function observeLazyImgs(root) {
    const scope = root || document;
    // Clear shimmer on any native loading="lazy" images that already finished decoding
    scope
      .querySelectorAll('img.img-shimmer:not([data-mon]):not([data-map]):not([data-trspr]):not([data-item])')
      .forEach(_clearShimmerWhenReady);
    const imgs = scope.querySelectorAll('img[data-mon],img[data-map],img[data-trspr],img[data-item]');
    // A mounted walkthrough card is already bounded by the virtualizer.
    // Resolve its local sprites now, including cards prepared by a deep link.
    if (!_imgObs || (isSpritePackReady() && scope.matches?.('#view-guide .vblock'))) {
      imgs.forEach(_hydrateImgEl);
      return;
    }
    imgs.forEach((img) => {
      if (img.dataset.hyd === '1') {
        return;
      }
      _imgObs.observe(img);
    });
  }
  function hydrateImgsNow(root) {
    if (!root) {
      return;
    }
    root.querySelectorAll('img[data-mon],img[data-map],img[data-trspr],img[data-item]').forEach(_hydrateImgEl);
  }

  // Sticky Header Offset & Foolproof Scroll-To-Anchor Engine
  function getNavBarHeight() {
    const tb = document.querySelector('#guide-topbar') || document.querySelector('.topbar');
    return tb ? Math.floor(tb.getBoundingClientRect().height) : 44;
  }
  function getRibbonHeight() {
    const qx = document.querySelector('.qx-ribbon');
    return qx ? Math.floor(qx.getBoundingClientRect().height) : 0;
  }
  function getJourneyHeight() {
    const jd = document.querySelector('#journey-dock');
    return jd ? Math.floor(jd.getBoundingClientRect().height) : 0;
  }
  function getTopbarHeight() {
    const hdr = document.querySelector('#site-header');
    if (hdr) {
      const h = Math.floor(hdr.getBoundingClientRect().height);
      if (h > 0) {
        return h;
      }
    }
    return getNavBarHeight() + getRibbonHeight() + getJourneyHeight();
  }
  function getStickyHeaderOffset(el) {
    return computeStickyHeaderOffset(getTopbarHeight(), el);
  }
  function getScrollBottomPad() {
    const lsBar = document.querySelector('#ls-live-bar');
    const hasBar = Boolean(lsBar && !lsBar.hidden && lsBar.getBoundingClientRect().height > 0);
    return hasBar ? 76 : 52;
  }
  let _stkCardRaf = 0;
  const _stkHdrCache = new WeakMap();
  const _stuckSet = new Set();
  function _invalidateStkCache(sec) {
    if (sec) {
      _stkHdrCache.delete(sec);
    }
  }
  function _getSecStkHdrs(sec) {
    let list = _stkHdrCache.get(sec);
    if (!list) {
      list = [...sec.querySelectorAll(_STK_CARD_HDR_SEL)].map((hdr) => {
        const card = hdr.parentElement;
        const bigTtl =
          card && hdr.classList.contains('card-stk-hdr')
            ? card.querySelector('.mp-title, .mb-title, .sd-hdr h3, .gp-banner h3')
            : null;
        return { hdr, card, bigTtl, isCardStk: hdr.classList.contains('card-stk-hdr') };
      });
      _stkHdrCache.set(sec, list);
    }
    return list;
  }
  function syncStickyCardTitles() {
    const view = document.documentElement.dataset.view || 'guide';
    if (view === 'dex') {
      if (_stuckSet.size > 0) {
        _stuckSet.forEach((hdr) => hdr.classList.remove('is-stuck', 'show-sticky-title'));
        _stuckSet.clear();
      }
      return;
    }
    const tbH = _lastTopbarH > 0 ? _lastTopbarH : getTopbarHeight();
    const vh = window.innerHeight || 900;
    const rootId = view === 'ref' ? 'view-ref' : view === 'profile' ? 'view-profile' : 'view-guide';
    const root = document.querySelector(`#${rootId}`) || document;
    // The walkthrough owns its chapter shells for the lifetime of the view.
    // Its direct children stay stable while thousands of descendants change.
    const containers =
      view === 'guide' && root !== document
        ? root.children
        : root.querySelectorAll(':scope > section, section.chapter, section.appendix');
    const scopes = containers.length > 0 ? containers : [root];

    // Phase 1: Pure DOM layout reads (zero writes  -  eliminates forced synchronous reflow thrashing!)
    const nextStuck = new Map();
    for (let si = 0; si < scopes.length; si++) {
      const sec = scopes[si];
      if (sec.classList?.contains('lazy-sec')) {
        continue;
      }
      const sr = sec.getBoundingClientRect();
      // Guide sections are in document order. Only the section crossing
      // the docking line can own a stuck header.
      if (view === 'guide' && sr.top > tbH + 2) break;
      if (sr.height === 0 || sr.bottom <= tbH || sr.top >= vh + 120) {
        continue;
      }
      const items = _getSecStkHdrs(sec);
      for (let i = 0; i < items.length; i++) {
        const it = items[i];
        if (!it.card) {
          continue;
        }
        const cr = it.card.getBoundingClientRect();
        if (cr.height === 0 || cr.bottom <= tbH || cr.top >= tbH + 2) {
          continue;
        }
        const hr = it.hdr.getBoundingClientRect();
        // The glass starts as soon as the bar docks. Swap the text only
        // after the large title scrolls behind it, including on reverse scroll.
        if (hr.top <= tbH + 2 && hr.bottom > tbH && cr.top < hr.top) {
          // A small dead band prevents fractional scroll bounce from repeatedly
          // reversing the transition while the large title crosses the glass.
          const threshold = it.hdr.classList.contains('show-sticky-title') ? 8 : 2;
          const compact =
            it.isCardStk && (!it.bigTtl || it.bigTtl.getBoundingClientRect().bottom <= hr.bottom + threshold);
          nextStuck.set(it.hdr, compact);
        }
      }
    }

    // Phase 2: Pure DOM writes (only touch elements whose stuck state actually changed!)
    _stuckSet.forEach((hdr) => {
      if (!nextStuck.has(hdr)) {
        hdr.classList.remove('is-stuck', 'show-sticky-title');
        _stuckSet.delete(hdr);
      }
    });
    nextStuck.forEach((compact, hdr) => {
      hdr.classList.toggle('show-sticky-title', compact);
      if (!_stuckSet.has(hdr)) {
        // The exported battle card carries its section accent on its border.
        if (hdr.classList.contains('sd-topbar') && hdr.parentElement.style.borderColor) {
          hdr.style.setProperty('--section-accent', hdr.parentElement.style.borderColor);
        }
        hdr.classList.add('is-stuck');
        _stuckSet.add(hdr);
      }
    });
  }
  function _schedStickyCardTitles() {
    // The sticky bar remains visible during flings. Keep it on the scroll
    // frame even when the heavier chapter mounting work is deferred.
    if (_stkCardRaf) return;
    _stkCardRaf = requestAnimationFrame(() => {
      _stkCardRaf = 0;
      syncStickyCardTitles();
    });
  }
  let _lastNavH = -1;
  let _lastQxH = -1;
  let _lastJourneyH = -1;
  let _lastTopbarH = -1;
  let _lastBotPad = -1;
  function syncHeaderOffsetVar() {
    const navH = getNavBarHeight();
    const qxH = getRibbonHeight();
    const journeyH = getJourneyHeight();
    const hdrEl = document.querySelector('#site-header');
    const hdrH = hdrEl ? Math.floor(hdrEl.getBoundingClientRect().height) : 0;
    const tbH = hdrH > 0 ? hdrH : navH + qxH + journeyH;
    const botPad = getScrollBottomPad();
    if (navH !== _lastNavH) {
      _lastNavH = navH;
      document.documentElement.style.setProperty('--nav-h', `${navH}px`);
    }
    if (qxH !== _lastQxH) {
      _lastQxH = qxH;
      document.documentElement.style.setProperty('--qx-h', `${qxH}px`);
    }
    if (journeyH !== _lastJourneyH) {
      _lastJourneyH = journeyH;
      document.documentElement.style.setProperty('--journey-h', `${journeyH}px`);
    }
    if (tbH !== _lastTopbarH) {
      _lastTopbarH = tbH;
      document.documentElement.style.setProperty('--topbar-h', `${tbH}px`);
      document.documentElement.style.setProperty('--hdr-offset', `${tbH + _STICKY_SCROLL_GAP}px`);
    }
    if (botPad !== _lastBotPad) {
      _lastBotPad = botPad;
      document.documentElement.style.setProperty('--scroll-bot-pad', `${botPad}px`);
    }
    _schedStickyCardTitles();
  }
  syncHeaderOffsetVar();
  window.addEventListener('resize', syncHeaderOffsetVar, { passive: true });
  window.addEventListener('scroll', _schedStickyCardTitles, { passive: true });
  const _shEl = document.querySelector('#site-header');
  const _tbEl = document.querySelector('#guide-topbar') || document.querySelector('.topbar');
  const _qxEl = document.querySelector('.qx-ribbon');
  const _jdEl = document.querySelector('#journey-dock');
  if (_shEl && 'ResizeObserver' in window) {
    new ResizeObserver(syncHeaderOffsetVar).observe(_shEl);
  }
  if (_qxEl && 'ResizeObserver' in window) {
    new ResizeObserver(syncHeaderOffsetVar).observe(_qxEl);
  }
  if (_jdEl && 'ResizeObserver' in window) {
    new ResizeObserver(syncHeaderOffsetVar).observe(_jdEl);
  }
  if (_tbEl && 'ResizeObserver' in window) {
    new ResizeObserver(syncHeaderOffsetVar).observe(_tbEl);
  }

  const guideMaps = __GUIDE_MAPS__;
  const guideOrder = __GUIDE_ORDER__;
  let guideSprites = {};
  import('./guide-sprites')
    .then(({ default: index }) => {
      guideSprites = index;
    })
    .catch(() => {});
  // Blob URLs still require a first load and decode. Warm each sprite once
  // across nearby cards, independently of the DOM and the map cache.
  const warmSprites = new Map();
  const spriteLimit = matchMedia('(max-width: 760px)').matches ? 96 : 256;
  function warmArtwork(id, index) {
    for (const key of guideMaps[id]?.[index] ?? []) preloadMapImg(key);
    if (!isSpritePackReady()) return;
    for (const key of guideSprites[id]?.[index] ?? []) {
      if (warmSprites.has(key)) continue;
      const group = key[0] === 'm' ? MON_IMG : key[0] === 't' ? TR_SPR_IMG : ITEM_ICONS;
      const url = group[key.slice(1)];
      if (!url?.startsWith('blob:')) continue;
      const image = new Image();
      image.decoding = 'async';
      image.src = url;
      // Let the browser schedule decoding alongside visible artwork.
      // Explicitly decoding every icon here can stall a reversing gesture.
      warmSprites.set(key, image);
      if (warmSprites.size > spriteLimit) warmSprites.delete(warmSprites.keys().next().value);
    }
  }
  const _sectionBlocks = Object.create(null);
  const _sectionPacks = Object.create(null);
  const _packUrlToMeta = Object.create(null);
  const _mountedVBlocks = new Set();
  const chapterSlots = new WeakMap();
  const _vbCapturedSpecs = new WeakMap();
  // Keep one smaller window while reading. The outer observer still warms
  // text and images, and the 2,000px observer promotes cards before arrival.
  const readingMargin = 3400;
  const blockMargin = 5600;
  const sectionMargin = 6400;
  const _vbMountQueue = new Set();
  const _secHydQueue = new Set();
  let _mountDrainRaf = 0;
  let _flushLazyRaf = 0;
  let _evictTimer = 0;

  function _populateVBlockSkeleton(el) {
    if (!el || el.dataset.vbMounted === '1' || el.dataset.vbSkel === '1') {
      return;
    }
    // Guide slots already reserve their measured height. Build real cards
    // directly without constructing and discarding an intermediate tree.
    if (guideMaps[el.dataset.vbSec]) return;
    const spec = _vbCapturedSpecs.get(el) || inferVBlockSpec(el);
    if (!spec || spec.length === 0) {
      return;
    }
    el.innerHTML = buildVBlockSkeletonHtml(spec);
    el.dataset.vbSkel = '1';
    el.classList.add('is-skel-vis');
    el.setAttribute('aria-busy', 'true');
  }

  function _clearVBlockSkeleton(el) {
    if (!el || el.dataset.vbMounted === '1' || el.dataset.vbLoading === '1') {
      return;
    }
    if (el.dataset.vbSkel === '1') {
      el.textContent = '';
      delete el.dataset.vbSkel;
      el.classList.remove('is-skel-vis');
      el.removeAttribute('aria-busy');
    }
  }

  // Lazy skeleton visibility observer: ONLY keeps skeleton DOM & GPU sweep active
  // Within ~2800px of the viewport (eliminates 8,000+ offscreen skeleton nodes!).
  const _skelObs =
    'IntersectionObserver' in window
      ? new IntersectionObserver(
          (entries) => {
            for (const ent of entries) {
              const t = ent.target;
              if (t.classList.contains('sec-skel')) {
                // The section reserves its own height. Keep detailed skeletons out of
                // hidden routes and distant chapters, even on a cold deep link.
                if (ent.isIntersecting && !t.hasChildNodes() && t.parentElement && !_isFastScrolling) {
                  t.innerHTML = buildSectionSkeletonHtml(t.parentElement.id);
                } else if (!ent.isIntersecting && t.hasChildNodes()) {
                  t.replaceChildren();
                }
                t.classList.toggle('is-skel-vis', ent.isIntersecting);
                continue;
              }
              if (t.dataset.vbMounted === '1') {
                _skelObs.unobserve(t);
                continue;
              }
              if (ent.isIntersecting) {
                _populateVBlockSkeleton(t);
                t.classList.add('is-skel-vis');
              } else {
                t.classList.remove('is-skel-vis');
                // Keep nearby skeleton markup so scrolling still has texture; only strip
                // when well off-screen (eviction / far leave). Clearing at 2.8k left empty voids.
                const r = ent.boundingClientRect;
                const vh = window.innerHeight || 900;
                if (r.bottom < -7200 || r.top > vh + 7200) {
                  _clearVBlockSkeleton(t);
                }
              }
            }
          },
          { rootMargin: '2800px 0px' },
        )
      : null;

  // The outer ring only parses inert HTML. No connected nodes, observers,
  // mutable tracker state or layout until a card enters the mount window.
  const preparedCards = new Map();
  const prepareQueue = new Set();
  const prepareLimit = matchMedia('(max-width: 760px)').matches ? 3 : 8;
  let preparing = false;
  function parseCard(html) {
    const template = document.createElement('template');
    template.innerHTML = replaceUiEmojis(html);
    return template.content;
  }
  function schedulePreparation() {
    if (preparing || !prepareQueue.size) return;
    preparing = true;
    const prepare = (deadline) => {
      preparing = false;
      if (!deadline || deadline.timeRemaining() >= 3) {
        // Predict one more step from the latest input. Do this in idle
        // time, so reversals reprioritize work without a wheel-time reflow.
        const lead = _scrollVelocity ? lastScrollDelta : 0;
        const center = innerHeight / 2 + lead;
        const candidates = [];
        for (const el of prepareQueue) {
          if (!el.isConnected || el.dataset.vbMounted || preparedCards.has(el)) {
            prepareQueue.delete(el);
            continue;
          }
          const r = el.getBoundingClientRect();
          const distance = Math.max(0, r.top - center, center - r.bottom);
          candidates.push({ el, distance });
        }
        candidates.sort((a, b) => a.distance - b.distance);
        for (const { el } of candidates) {
          prepareQueue.delete(el);

          const id = el.dataset.vbSec;
          const index = Number(el.dataset.vb);
          const { pack } = _findPackForIndex(id, index);
          const html = _sectionBlocks[id]?.[index] ?? (pack && getCachedBlockPackSync(pack.url)?.[index - pack.start]);
          if (!html) continue;
          if (preparedCards.size >= prepareLimit) preparedCards.delete(preparedCards.keys().next().value);
          preparedCards.set(el, { html, fragment: parseCard(html) });
          break;
        }
      }
      schedulePreparation();
    };
    if (window.requestIdleCallback) window.requestIdleCallback(prepare);
    else setTimeout(prepare, 32);
  }
  const nearCards = new WeakSet();
  const preparationObserver =
    globalThis.IntersectionObserver &&
    new IntersectionObserver(
      (entries) => {
        for (const { target, isIntersecting } of entries) {
          if (!isIntersecting || target.dataset.vbMounted) {
            nearCards.delete(target);
            prepareQueue.delete(target);
            preparedCards.delete(target);
            continue;
          }
          nearCards.add(target);
          const id = target.dataset.vbSec;
          const index = Number(target.dataset.vb);
          warmArtwork(id, index);
          const { pack } = _findPackForIndex(id, index);
          if (pack && !_sectionBlocks[id]?.[index] && !getCachedBlockPackSync(pack.url)) {
            if (navigator.connection?.saveData) continue;
            // Re-check membership after I/O so a jump cannot fill the queue
            // with stale work from the previous chapter.
            fetchBlockPack(pack.url)
              .then(() => {
                if (target.isConnected && !target.dataset.vbMounted && nearCards.has(target)) {
                  prepareQueue.add(target);
                  schedulePreparation();
                }
              })
              .catch(() => {});
          } else prepareQueue.add(target);
        }
        schedulePreparation();
      },
      { rootMargin: '15000px 0px' },
    );

  function _prefetchVBlockPack(el) {
    if (!el || el.dataset.vbMounted === '1') {
      return;
    }
    const secId = el.dataset.vbSec;
    const idx = Number(el.dataset.vb);
    const list = _sectionBlocks[secId];
    warmArtwork(secId, idx);
    if (list?.[idx]) {
      _prefetchAdjacentPacks(secId, idx);
      return;
    }
    const { pack } = _findPackForIndex(secId, idx);
    if (pack) {
      prefetchBlockPack(pack.url);
    }
  }

  function _scheduleMountDrain() {
    if (_mountDrainRaf) {
      return;
    }
    _mountDrainRaf = requestAnimationFrame(_drainMountQueue);
  }

  function _enqueueVBlockMount(el) {
    if (!el || el.dataset.vbMounted === '1') {
      return;
    }
    _vbMountQueue.add(el);
    _scheduleMountDrain();
  }

  function _enqueueSectionHydrate(sec) {
    if (!sec?.classList?.contains('lazy-sec')) {
      return;
    }
    _secHydQueue.add(sec);
    _scheduleMountDrain();
  }

  function _scheduleFlushVisibleLazy() {
    if (_flushLazyRaf) {
      return;
    }
    _flushLazyRaf = requestAnimationFrame(() => {
      _flushLazyRaf = 0;
      _flushVisibleLazy();
    });
  }

  const _vbRetryTimers = new WeakMap();
  const _secRetryTimers = new WeakMap();
  let _staleReloadPending = false;

  function _clearCachedIndexAndReload() {
    const purge = Effect.gen(function* purgeShell() {
      if (typeof caches === 'undefined') {
        return;
      }
      const keys = yield* load(async () => caches.keys());
      const urls = ['./', './index.html', location.origin + location.pathname];
      yield* Effect.forEach(
        keys,
        (key) =>
          Effect.gen(function* purgeCache() {
            const cache = yield* load(async () => caches.open(key));
            yield* Effect.forEach(urls, (url) => optional(async () => cache.delete(url)), parallel);
          }).pipe(Effect.ignore),
        { concurrency: 3 },
      );
    });
    Effect.runFork(
      purge.pipe(
        Effect.ignore,
        Effect.ensuring(
          Effect.sync(() => {
            window.location.reload();
          }),
        ),
      ),
    );
  }

  function _triggerStaleAssetReload() {
    if (_staleReloadPending) {
      return true;
    }
    if (typeof navigator !== 'undefined' && navigator.onLine === false) {
      return false;
    }
    let store = null;
    try {
      store = window.sessionStorage;
    } catch {}
    if (!shouldAutoReloadForStaleAsset(Date.now(), store)) {
      return false;
    }
    _staleReloadPending = true;
    _clearCachedIndexAndReload();
    return true;
  }

  function _showVBlockErrorBtn(el, isStale) {
    if (!el || el.dataset.vbMounted === '1') {
      return;
    }
    let btn = el.querySelector(':scope > .vb-chunk-error');
    if (!btn) {
      btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'sec-chunk-loading is-error vb-chunk-error';
      el.insertBefore(btn, el.firstChild);
    }
    if (isStale) {
      btn.textContent = 'Guide updated  -  tap to reload.';
      btn.onclick = () => {
        _clearCachedIndexAndReload();
      };
    } else {
      btn.textContent = 'Failed to load section  -  tap to retry.';
      btn.onclick = () => {
        btn.remove();
        delete el.dataset.vbRetry;
        _mountVBlock(el, { force: true });
      };
    }
  }

  // Resolve all lanes intersecting a destination. Reads are batched before
  // writes. A real card can be shorter than its measured size, so repeat
  // after every batch until the bottom edge is covered too.
  function mountScrollDestination(current, delta = 0, attempted = new Set()) {
    const root = document.getElementById('view-guide');
    if (!root || !current()) return;
    const opts = { force: true, viewport: true, current };
    while (current()) {
      const top = getTopbarHeight() + delta;
      const bottom = innerHeight + delta;
      const visible = [];
      for (const chapter of root.children) {
        if (!chapter.classList.contains('chapter')) continue;
        const bounds = chapter.getBoundingClientRect();
        if (bounds.top >= bottom) break;
        if (bounds.bottom <= top) continue;
        if (chapter.classList.contains('lazy-sec')) {
          if (!attempted.has(chapter)) visible.push(chapter);
        } else {
          for (const slot of chapterSlots.get(chapter) ?? []) {
            if (slot.dataset.vbMounted || attempted.has(slot)) continue;
            const r = slot.getBoundingClientRect();
            if (r.width && r.height && r.top < bottom && r.bottom > top) visible.push(slot);
          }
        }
        if (bounds.bottom >= bottom) break;
      }
      if (!visible.length) return;
      const pending = [];
      for (const node of visible) {
        attempted.add(node);
        const section = node.classList.contains('lazy-sec');
        if (section) _secHydQueue.delete(node);
        else _vbMountQueue.delete(node);
        const result = section ? hydrateSection(node, opts) : _mountVBlock(node, opts);
        if (result && (section ? node.classList.contains('lazy-sec') : !node.dataset.vbMounted)) pending.push(result);
      }
      if (pending.length) {
        return Promise.allSettled(pending).then(() => {
          if (current()) return mountScrollDestination(current, delta, attempted);
        });
      }
    }
  }

  // Native scroll, scrollbar dragging and keyboard input can cross the
  // observer margins without a wheel event. Invalidate old network work
  // on every movement, even a one-pixel reversal.
  let viewportRevision = 0;
  let viewportLoading = false;
  function coverCurrentViewport() {
    const revision = viewportRevision;
    const loading = mountScrollDestination(
      () => revision === viewportRevision && appState.view === 'guide' && !_isAnchorScrolling && !_isBootHydrating,
    );
    viewportLoading = Boolean(loading);
    loading?.finally(() => {
      if (revision === viewportRevision) viewportLoading = false;
    });
  }

  // WebKit can latch a wheel sequence to the element under its first event.
  // Removing that subtree during the sequence drops subsequent input.
  let wheelOrigin = null;
  // Never queue movement or take over the tail of a gesture. Only
  // individual large steps can outrun the compositor's painted margin.
  // Apply each such delta once, in the input task, even on a cold cache.
  function largeWheelStep(event) {
    return Math.abs(event.deltaY) >= (safariWheel ? Math.max(1200, innerHeight) : 480);
  }
  function prepareLargeStep(event) {
    if (
      (!safariWheel && !largeWheelStep(event)) ||
      !event.cancelable ||
      event.defaultPrevented ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey ||
      event.deltaMode ||
      Math.abs(event.deltaX) >= Math.abs(event.deltaY) ||
      appState.view !== 'guide' ||
      _isBootHydrating ||
      isBodyScrollLocked() ||
      document.querySelector('dialog[open]')
    )
      return;
    for (const node of event.composedPath()) {
      if (node === document.body || node === document.documentElement) break;
      if (!(node instanceof HTMLElement)) continue;
      if (node.scrollHeight > node.clientHeight && /auto|scroll/.test(getComputedStyle(node).overflowY)) return;
    }
    event.preventDefault();
    // WebKit can drop the first delta when a blocking listener hands the
    // gesture back. Apply that sample once without mounting or measuring
    // the destination. All remaining trackpad samples are native.
    if (safariWheel && !largeWheelStep(event)) {
      window.scrollBy({ left: event.deltaX, top: event.deltaY, behavior: 'instant' });
      return;
    }
    const revision = ++viewportRevision;
    const delta = Math.max(-scrollY, Math.min(event.deltaY, _pageMaxScrollY() - scrollY));
    const loading = mountScrollDestination(() => revision === viewportRevision && appState.view === 'guide', delta);
    const before = scrollY;
    window.scrollBy({ top: event.deltaY, behavior: 'instant' });
    // A cold destination still needs the scroll listener to resume hydration
    // at the new coordinates. A fully prepared one needs no second layout.
    preparedScrollY = !loading && scrollY !== before ? scrollY : null;
  }
  // Keep sustained ordinary trackpad scrolling on the compositor thread.
  let wheelIdle = 0;
  let smallSteps = 0;
  function armLargeSteps() {
    wheelIdle = 0;
    smallSteps = 0;
    window.addEventListener('wheel', prepareLargeStep, { passive: false, capture: safariWheel });
  }
  // Only pre-mount full-screen Safari jumps. Hand ordinary gestures back
  // after their first sample and leave the entire momentum tail alone.
  const safariWheel = document.documentElement.dataset.safari === '1';
  armLargeSteps();
  window.addEventListener(
    'wheel',
    (event) => {
      wheelOrigin = event.target.closest?.('.vblock');
      if (wheelIdle) clearTimeout(wheelIdle);
      if (largeWheelStep(event)) {
        smallSteps = 0;
        if (wheelIdle) armLargeSteps();
        return;
      }
      // Reset even after a one- or two-sample tail. Otherwise the first
      // small input of the next gesture disarms its accelerating step.
      if (++smallSteps === (safariWheel ? 1 : 3)) window.removeEventListener('wheel', prepareLargeStep, safariWheel);
      // A long paint can separate two samples in the same native gesture.
      // Avoid rebuilding WebKit's blocking event region mid-scroll.
      wheelIdle = setTimeout(armLargeSteps, safariWheel || smallSteps >= 3 ? 400 : scrollSettleDelayMs(true));
    },
    { passive: true },
  );

  // A modal can stay open indefinitely. Resume pending work on the final
  // unlock instead of running an animation loop behind the dialog.
  new MutationObserver(() => {
    if (!isBodyScrollLocked() && (_vbMountQueue.size || _secHydQueue.size)) _scheduleMountDrain();
  }).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });

  function _drainMountQueue() {
    _mountDrainRaf = 0;
    if (skippingWindow() || isBodyScrollLocked()) return;
    if (_isBootHydrating && document.documentElement.dataset.bootHash !== '1') {
      _finishBootHashReveal();
    }
    if (_isAnchorScrolling || _isBootHydrating) {
      return;
    }
    // A prepared jump already has its visible blocks. Let the browser paint
    // before mounting offscreen maps. New user input clears the anchor.
    if (_activeAnchor?.painting) {
      _scheduleMountDrain();
      return;
    }
    // Keep up with sustained gestures by mounting ahead of the viewport.
    // The wide observers only signal once when a slot enters their margin.
    const flinging = _isFastScrolling;
    const vh = window.innerHeight || 900;
    const centerY = vh * 0.5;
    const anchorCutoff = getTopbarHeight();
    // Prefetch further ahead so steady scrolling hits real cards, not empty shells.
    const reading = appState.view === 'guide' && !flinging && _scrollVelocity === 0;
    const behind = reading ? readingMargin : blockMargin;
    const ahead = reading
      ? readingMargin
      : flinging
        ? sectionMargin
        : Math.min(7200, Math.max(3600, _scrollVelocity * 0.22));
    const t0 = performance.now();
    const BUDGET_MS = flinging ? 4 : 8.5;

    // An offscreen chapter must never consume the frame budget while
    // another chapter still has an exposed slot. Check both grid lanes.
    for (const slot of _vbMountQueue) {
      if (!slot.isConnected || slot.dataset.vbMounted) continue;
      const r = slot.getBoundingClientRect();
      if (r.width && r.top < vh && r.bottom > anchorCutoff) {
        coverCurrentViewport();
        if (viewportLoading || performance.now() - t0 >= BUDGET_MS) {
          _scheduleMountDrain();
          return;
        }
        break;
      }
    }

    // 1. Hydrate at most 1 queued lazy section per frame (closest to viewport first)
    if (_secHydQueue.size > 0) {
      const secCands = [];
      _secHydQueue.forEach((sec) => {
        if (!sec.isConnected || !sec.classList.contains('lazy-sec')) {
          _secHydQueue.delete(sec);
          return;
        }
        const r = sec.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) {
          _secHydQueue.delete(sec);
          return;
        }
        if (r.bottom < -sectionMargin || r.top > vh + Math.max(3200, ahead)) {
          _secHydQueue.delete(sec);
          return;
        }
        // Avoid mounting behind an active downward fling.
        if (_shouldDeferAbove(r.bottom, anchorCutoff)) {
          if (sec.dataset?.chunk) {
            prefetchSectionChunk(sec.dataset.chunk);
          }
          _secHydQueue.delete(sec);
          return;
        }
        const dist =
          r.top <= vh && r.bottom >= 0 ? 0 : Math.min(Math.abs(r.top - centerY), Math.abs(r.bottom - centerY));
        secCands.push({ sec, dist });
      });
      if (secCands.length > 0) {
        secCands.sort((a, b) => a.dist - b.dist);
        const picked = secCands[0].sec;
        _secHydQueue.delete(picked);
        hydrateSection(picked, { fromDrain: true }).catch(() => {});
        if (flinging || performance.now() - t0 >= BUDGET_MS) {
          if (_secHydQueue.size > 0 || _vbMountQueue.size > 0) {
            _scheduleMountDrain();
          }
          return;
        }
      }
    }

    // 2. Mount queued .vblock slots incrementally within per-frame time budget (on-screen first!)
    if (_vbMountQueue.size > 0) {
      const vbCands = [];
      _vbMountQueue.forEach((vb) => {
        if (!vb.isConnected || vb.dataset.vbMounted === '1') {
          _vbMountQueue.delete(vb);
          return;
        }
        const r = vb.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) {
          _vbMountQueue.delete(vb);
          return;
        }
        if (r.bottom < -behind || r.top > vh + ahead || (flinging && lastScrollDelta >= blockMargin && r.top >= vh)) {
          _vbMountQueue.delete(vb);
          return;
        }
        const secId = vb.dataset.vbSec;
        const idx = Number(vb.dataset.vb);
        const { pack } = _findPackForIndex(secId, idx);
        const isCached = Boolean(_sectionBlocks[secId]?.[idx]) || Boolean(pack && getCachedBlockPackSync(pack.url));
        // Warm the pack even if the card is behind the reader.
        if (_shouldDeferAbove(r.bottom, anchorCutoff)) {
          _prefetchVBlockPack(vb);
          _vbMountQueue.delete(vb);
          return;
        }
        // A multi-screen wheel jump can cross the next chapter boundary.
        // Expanding the departing chapter would push the destination away.
        // Keep the slot queued in case the gesture stops here.
        if (flinging && lastScrollDelta >= blockMargin && performance.now() - _lastScrollTs < SLOW_SCROLL_SETTLE_MS) {
          const chapter = vb.closest('section.chapter');
          if (chapter && chapter.getBoundingClientRect().bottom < vh + lastScrollDelta) {
            _prefetchVBlockPack(vb);
            return;
          }
        }
        const inView = r.top < vh && r.bottom > 0;
        const dist = Math.max(0, r.top - centerY, centerY - r.bottom);
        vbCands.push({ vb, inView, dist, isCached });
      });

      vbCands.sort((a, b) => (a.inView === b.inView ? a.dist - b.dist : a.inView ? -1 : 1));
      const maxPerFrame = flinging ? 1 : 3;
      let mountedCount = 0;
      for (let i = 0; i < vbCands.length; i++) {
        const { vb, isCached } = vbCands[i];
        _vbMountQueue.delete(vb);
        if (!isCached) {
          // Kick off async pack fetch (cheap, non-blocking); arrival will re-enqueue
          _mountVBlock(vb);
          continue;
        }
        _mountVBlock(vb);
        mountedCount++;
        if (mountedCount >= maxPerFrame || performance.now() - t0 >= 4) {
          break;
        }
      }
    }

    if (_vbMountQueue.size > 0 || _secHydQueue.size > 0) {
      _scheduleMountDrain();
    }
  }

  // When a pack ages out of the bounded LRU RAM cache, release its strings from _sectionBlocks
  // So JS heap stays strictly capped on mobile (re-reads from Service Worker Cache Storage in ~2ms).
  setPackEvictHandler((url) => {
    const info = _packUrlToMeta[url];
    if (!info) {
      return;
    }
    const list = _sectionBlocks[info.secId];
    if (!list) {
      return;
    }
    for (let k = 0; k < info.count; k++) {
      list[info.start + k] = undefined;
    }
  });

  function _findPackForIndex(secId, idx) {
    const packs = _sectionPacks[secId];
    if (!packs || packs.length === 0) {
      return { pack: null, packIdx: -1 };
    }
    for (let i = 0; i < packs.length; i++) {
      const p = packs[i];
      if (idx >= p.start && idx < p.start + p.count) {
        return { pack: p, packIdx: i };
      }
    }
    return { pack: null, packIdx: -1 };
  }

  function _prefetchAdjacentPacks(secId, idx) {
    const packs = _sectionPacks[secId];
    if (!packs || packs.length === 0) {
      return;
    }
    const { packIdx } = _findPackForIndex(secId, idx);
    if (packIdx < 0) {
      // Head blocks mounted -> prefetch pack 0 immediately so scrolling down is 0ms!
      if (packs[0]) {
        prefetchBlockPack(packs[0].url);
      }
      return;
    }
    if (packs[packIdx + 1]) {
      prefetchBlockPack(packs[packIdx + 1].url);
    }
    if (packIdx > 0 && packs[packIdx - 1]) {
      prefetchBlockPack(packs[packIdx - 1].url);
    }
  }

  // A deferred slot stays inside the wide prefetch margin on reversal.
  // Observe it again as it crosses the viewport, even during a fling.
  const viewportObserver =
    globalThis.IntersectionObserver &&
    new IntersectionObserver(
      /** @param {readonly Readonly<{isIntersecting: boolean, target: Readonly<{classList: Pick<DOMTokenList, "contains">}>}>[]} entries - Slots crossing the render margin. */
      (entries) => {
        if (_isAnchorScrolling || _isBootHydrating) {
          return;
        }
        for (const { target, isIntersecting } of entries) {
          if (!isIntersecting) {
            continue;
          }
          if (target.classList.contains('lazy-sec')) {
            if (target.dataset?.chunk) {
              prefetchSectionChunk(target.dataset.chunk);
            }
            _enqueueSectionHydrate(target);
          } else if (target.classList.contains('vblock')) {
            _prefetchVBlockPack(target);
            _enqueueVBlockMount(target);
          }
        }
      },
      // A slow scroll can drop a candidate at the outer prefetch margin.
      // Give it another chance while it is still a screen away, before
      // the browser exposes the first strip at either edge.
      { rootMargin: '2000px 0px' },
    );

  // Retire blocks as they leave the render window, even during a long fling.
  // Keep a wider margin than _vbObs so eviction cannot immediately remount
  // the same block. The observer supplies measured heights without a layout
  // sweep over every mounted card on each scroll event.
  const retentionMargin = blockMargin + 1000;
  const retentionObserver =
    globalThis.IntersectionObserver &&
    new IntersectionObserver(
      (entries) => {
        if (
          _isBootHydrating ||
          _isAnchorScrolling ||
          pendingLandingToken === _anchorJumpToken ||
          (_activeAnchor && performance.now() < _activeAnchor.until) ||
          appState.view !== 'guide'
        )
          return;
        for (const { target, isIntersecting, boundingClientRect: rect } of entries) {
          if (
            target === wheelOrigin ||
            isIntersecting ||
            !rect.height ||
            !target.isConnected ||
            !target.closest('#view-guide')
          )
            continue;
          if (rect.bottom < -retentionMargin || rect.top > innerHeight + retentionMargin) {
            _evictVBlock(target, rect.height);
          }
        }
      },
      { rootMargin: retentionMargin + 'px 0px' },
    );

  function _evictVBlock(el, measuredH, capturedSpec) {
    if (el?.dataset.vbMounted !== '1') {
      return;
    }
    if (el.contains(document.activeElement)) {
      return;
    }
    if (el.querySelector('details[open]')) {
      return;
    }
    const h = measuredH > 0 ? measuredH : el.getBoundingClientRect().height;
    if (capturedSpec && capturedSpec.length > 0) {
      _vbCapturedSpecs.set(el, capturedSpec);
    }
    if (h > 0) {
      el.style.minHeight = h.toFixed(2) + 'px';
    }
    for (const vp of el.querySelectorAll('.atlas-viewport')) atlasObserver.unobserve(vp);
    el.textContent = '';
    delete el.dataset.vbMounted;
    delete el.dataset.vbSkel;
    el.classList.remove('is-skel-vis');
    el.removeAttribute('aria-busy');
    el.dataset.vbEvicted = '1';
    retentionObserver?.unobserve(el);
    _mountedVBlocks.delete(el);
    const hostSec = el.closest('section.chapter, section.appendix');
    if (hostSec) {
      _invalidateStkCache(hostSec);
    }
    if (_vbObs) {
      _vbObs.observe(el);
    }
    if (el instanceof Element) {
      viewportObserver?.observe(el);
    }
    if (_skelObs && !guideMaps[el.dataset.vbSec]) {
      _skelObs.observe(el);
    }
  }

  function _evictFarVBlocks() {
    if (_mountedVBlocks.size <= 3) {
      return;
    }
    const now = performance.now();
    // The idle sweep catches protected anchors and browsers without observers.
    if (
      _isFastScrolling ||
      _isAnchorScrolling ||
      pendingLandingToken === _anchorJumpToken ||
      (_activeAnchor && now < _activeAnchor.until) ||
      now - _lastScrollTs < 260
    ) {
      _schedEvictVBlocks();
      return;
    }
    const vh = window.innerHeight || 900;
    const isNarrow = window.innerWidth <= 768;
    const evictMargin = appState.view === 'guide' ? readingMargin + 200 : isNarrow ? blockMargin + 200 : 7800;
    // Phase 1: Pure layout reads (zero writes  -  avoids N forced reflows!)
    const toEvict = [];
    let hasAbove = false;
    _mountedVBlocks.forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) {
        return;
      }
      if (r.bottom < -evictMargin) {
        toEvict.push([el, r.height, guideMaps[el.dataset.vbSec] ? null : captureVBlockSpec(el)]);
        hasAbove = true;
      } else if (r.top > vh + evictMargin) {
        toEvict.push([el, r.height, guideMaps[el.dataset.vbSec] ? null : captureVBlockSpec(el)]);
      }
    });
    if (toEvict.length === 0) {
      return;
    }
    // Capture visual anchor BEFORE evicting blocks above the viewport so Safari never bounces
    let anchorEl = null;
    let prevAnchorTop = null;
    if (hasAbove) {
      if (_activeAnchor?.el && document.body.contains(_activeAnchor.el)) {
        anchorEl = _activeAnchor.el;
      } else {
        const probeY = Math.min(vh - 20, getStickyHeaderOffset() + 24);
        const hit = document.elementFromPoint(Math.round((window.innerWidth || 1200) / 2), probeY);
        anchorEl =
          hit?.closest?.('section.chapter, section.appendix, .route-spread, .boss-spread, .area-card, .ch-banner') ||
          hit;
      }
      if (anchorEl?.getBoundingClientRect) {
        prevAnchorTop = anchorEl.getBoundingClientRect().top;
      }
    }
    // Phase 2: Pure DOM writes
    for (let i = 0; i < toEvict.length; i++) {
      _evictVBlock(toEvict[i][0], toEvict[i][1], toEvict[i][2]);
    }
    // Compensate synchronously before paint so eviction above the viewport causes 0.0px jump
    if (hasAbove && !_pinActiveAnchor() && anchorEl && prevAnchorTop !== null && anchorEl.isConnected) {
      const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
      if (Math.abs(residual) >= 2) {
        window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
        _lastScrollY = window.scrollY || window.pageYOffset || 0;
        _lastScrollTs = performance.now();
      }
    }
  }

  function _schedEvictVBlocks() {
    if (_evictTimer) {
      return;
    }
    _evictTimer = setTimeout(() => {
      _evictTimer = 0;
      if (!_isAnchorScrolling) {
        _evictFarVBlocks();
      }
    }, 360);
  }

  function _injectVBlockHtml(el, htmlStr, opts) {
    if (opts?.current && !opts.current()) {
      delete el.dataset.vbLoading;
      return false;
    }
    if (!el || el.dataset.vbMounted === '1' || !htmlStr) {
      return false;
    }
    // Build the floor cards before the block is measured, including on cold deep links.
    if (!coreReady && htmlStr.includes('data-gym-layout=')) {
      return ensureCoreLoaded().then(
        () => el.isConnected && _injectVBlockHtml(el, htmlStr, opts),
        () => {
          delete el.dataset.vbLoading;
          if (!opts?.current || opts.current()) _showVBlockErrorBtn(el, false);
          return false;
        },
      );
    }
    const skipAnchor = _suppressAboveAnchor || opts?.skipAnchor;
    const rectBefore = skipAnchor ? null : el.getBoundingClientRect();
    const anchorCutoff = getTopbarHeight();
    const strictlyAbove = !skipAnchor && rectBefore && rectBefore.bottom <= anchorCutoff;
    let anchorEl = null;
    let prevAnchorTop = null;
    if (strictlyAbove) {
      const cand = _findFollowingAnchor(el);
      if (cand) {
        anchorEl = cand;
        prevAnchorTop = cand.getBoundingClientRect().top;
      }
    }
    const prepared = preparedCards.get(el);
    preparedCards.delete(el);
    prepareQueue.delete(el);
    const fragment = prepared?.html === htmlStr ? prepared.fragment : parseCard(htmlStr);
    _prehydrateFragment(fragment);
    const arriving =
      rectBefore &&
      rectBefore.bottom > anchorCutoff &&
      rectBefore.top < innerHeight &&
      !_isBootHydrating &&
      !_isAnchorScrolling &&
      !opts?.intent &&
      el.closest('#view-guide');
    if (
      arriving ||
      opts?.viewport ||
      (rectBefore?.bottom > -blockMargin && rectBefore?.top < innerHeight + blockMargin)
    )
      hydrateImgsNow(fragment);
    el.replaceChildren(fragment);
    el.style.minHeight = '';
    el.dataset.vbMounted = '1';
    delete el.dataset.vbEvicted;
    delete el.dataset.vbLoading;
    delete el.dataset.vbRetry;
    delete el.dataset.vbSkel;
    const prevTimer = _vbRetryTimers.get(el);
    if (prevTimer) {
      clearTimeout(prevTimer);
      _vbRetryTimers.delete(el);
    }
    el.classList.remove('is-skel-vis');
    el.removeAttribute('aria-busy');
    _mountedVBlocks.add(el);
    retentionObserver?.observe(el);
    _vbMountQueue.delete(el);
    viewportObserver?.unobserve(el);
    if (_vbObs) {
      _vbObs.unobserve(el);
    }
    if (_skelObs) {
      _skelObs.unobserve(el);
    }
    // Preload & pre-decode upcoming 3D maps in adjacent blocks so scrolling into them has 0 pop-in!
    if (!skippingWindow()) _preloadUpcomingMaps(el.dataset.vbSec, Number(el.dataset.vb));
    const hostSec = el.closest('section.chapter, section.appendix');
    if (hostSec) {
      _invalidateStkCache(hostSec);
    }
    if (!_pinActiveAnchor() && anchorEl && prevAnchorTop !== null) {
      const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
      if (Math.abs(residual) > 1) {
        window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
        _lastScrollY = window.scrollY || window.pageYOffset || 0;
        _lastScrollTs = performance.now();
      }
    }
    observeLazyImgs(el);
    upgradeWhereMapLinks(el).catch(() => {});
    if (typeof applyDiffScaling === 'function' && (getDiffMult() !== 0 || trainerProgress.size)) {
      if (trMonsReady) {
        applyDiffScaling(el);
      } else {
        ensureTrMonsLoaded()
          .then(() => {
            applyDiffScaling(el);
          })
          .catch(() => {});
      }
    }
    if (typeof applyGuideSeason === 'function' && _guideSeason !== 0) {
      applyGuideSeason(el);
    }
    requestAnimationFrame(() => {
      if (!el.dataset.vbMounted) return;
      _syncTrkRoot(el);
      if (typeof hydrateGiftChoices === 'function' && el.querySelector('.gift-choice-card')) {
        hydrateGiftChoices();
      }
      if (typeof syncScrollEdgeFades === 'function') {
        syncScrollEdgeFades(el);
      }
      if (!opts?.intent && !_isFastScrolling && window._refreshJourneyBar) {
        window._refreshJourneyBar();
      }
      _schedEvictVBlocks();
    });
    return true;
  }

  function _mountVBlock(el, opts) {
    if (!el || el.dataset.vbMounted === '1') {
      return false;
    }
    const secId = el.dataset.vbSec;
    const idx = Number(el.dataset.vb);
    const list = _sectionBlocks[secId];
    const htmlStr = list?.[idx];
    if (htmlStr) {
      _prefetchAdjacentPacks(secId, idx);
      return _injectVBlockHtml(el, htmlStr, opts);
    }
    const { pack } = _findPackForIndex(secId, idx);
    if (!pack) {
      return false;
    }
    const cachedPack = getCachedBlockPackSync(pack.url);
    if (cachedPack) {
      if (!_sectionBlocks[secId]) {
        _sectionBlocks[secId] = [];
      }
      for (let k = 0; k < cachedPack.length; k++) {
        _sectionBlocks[secId][pack.start + k] = cachedPack[k];
      }
      _prefetchAdjacentPacks(secId, idx);
      if (_sectionBlocks[secId][idx]) {
        return _injectVBlockHtml(el, _sectionBlocks[secId][idx], opts);
      }
    }
    if (el.dataset.vbLoading === '1' && !opts?.force) {
      return false;
    }
    el.dataset.vbLoading = '1';
    const prevErr = el.querySelector(':scope > .vb-chunk-error');
    if (prevErr) {
      prevErr.remove();
    }
    _populateVBlockSkeleton(el);
    const force = Boolean(opts && (opts.skipAnchor || opts.force));
    return fetchBlockPack(pack.url)
      .then((packBlocks) => {
        delete el.dataset.vbLoading;
        if (!_sectionBlocks[secId]) {
          _sectionBlocks[secId] = [];
        }
        for (let k = 0; k < packBlocks.length; k++) {
          _sectionBlocks[secId][pack.start + k] = packBlocks[k];
        }
        if (opts?.current && !opts.current()) return false;
        _prefetchAdjacentPacks(secId, idx);
        if (el.dataset.vbMounted === '1') {
          return true;
        }
        if (!force) {
          const r = el.getBoundingClientRect();
          const vh = window.innerHeight || 900;
          const anchorCutoff = getTopbarHeight();
          if (
            (r.width === 0 && r.height === 0) ||
            r.bottom < -blockMargin ||
            r.top > vh + blockMargin ||
            _shouldDeferAbove(r.bottom, anchorCutoff)
          ) {
            if (_vbObs) {
              _vbObs.observe(el);
            }
            return false;
          }
          if (r.top < vh && r.bottom > anchorCutoff && !_isAnchorScrolling && !_isBootHydrating) {
            return _injectVBlockHtml(el, _sectionBlocks[secId][idx], opts);
          }
          // Queue through the frame-budgeted drainer so 4 blocks from one pack never freeze a frame.
          _enqueueVBlockMount(el);
          return true;
        }
        // Forced anchor jump mounts immediately so scrollToAnchor resolves synchronously
        return _injectVBlockHtml(el, _sectionBlocks[secId][idx], opts);
      })
      .catch((error) => {
        delete el.dataset.vbLoading;
        if (opts?.current && !opts.current()) return false;
        if (!el.isConnected || el.dataset.vbMounted === '1') {
          return false;
        }
        if (_vbObs) {
          _vbObs.observe(el);
        }
        if (_skelObs && !guideMaps[el.dataset.vbSec]) {
          _skelObs.observe(el);
        }
        if (error?.isStaleAsset) {
          if (_triggerStaleAssetReload()) {
            return false;
          }
          _showVBlockErrorBtn(el, true);
          return false;
        }
        const attempt = Number(el.dataset.vbRetry || '0');
        const delay =
          typeof navigator === 'undefined' || navigator.onLine !== false ? computeRetryDelayMs(attempt) : null;
        if (delay === null) {
          _showVBlockErrorBtn(el, false);
        } else {
          el.dataset.vbRetry = String(attempt + 1);
          const prevTimer = _vbRetryTimers.get(el);
          if (prevTimer) {
            clearTimeout(prevTimer);
          }
          const tid = setTimeout(() => {
            _vbRetryTimers.delete(el);
            if (!el.isConnected || el.dataset.vbMounted === '1' || el.dataset.vbLoading === '1') {
              return;
            }
            const r = el.getBoundingClientRect();
            const vh = window.innerHeight || 900;
            if ((r.width > 0 || r.height > 0) && r.top < vh + 2400 && r.bottom > -1200) {
              _mountVBlock(el);
            }
          }, delay);
          _vbRetryTimers.set(el, tid);
        }
        return false;
      });
  }

  const _vbObs =
    'IntersectionObserver' in window
      ? new IntersectionObserver(
          (entries) => {
            if (_isAnchorScrolling || _isBootHydrating) {
              return;
            }
            const anchorCutoff = getTopbarHeight();
            for (const ent of entries) {
              if (!ent.isIntersecting) {
                continue;
              }
              const vb = ent.target;
              if (vb.dataset.vbMounted === '1') {
                _vbObs.unobserve(vb);
                continue;
              }
              // Always warm pack into RAM even when deferred; drain queue handles frame budgeting
              _prefetchVBlockPack(vb);
              if (_shouldDeferAbove(ent.boundingClientRect.bottom, anchorCutoff)) {
                continue;
              }
              _enqueueVBlockMount(vb);
            }
          },
          { rootMargin: `${blockMargin}px 0px` },
        )
      : null;

  function _flushVisibleLazy() {
    if (_isBootHydrating && document.documentElement.dataset.bootHash !== '1') {
      _finishBootHashReveal();
    }
    if (_isBootHydrating) {
      return;
    }
    // Mid-fling: never walk the whole document for mounts/decodes.
    if (_isFastScrolling) {
      return;
    }
    _lastFlushScrollY = window.scrollY || window.pageYOffset || 0;
    const vh = window.innerHeight || 900;
    const anchorCutoff = getTopbarHeight();
    // Phase 1: Pure layout reads (zero writes  -  eliminates interleaved forced reflows!)
    const secsToHyd = [];
    document.querySelectorAll('section.lazy-sec').forEach((sec) => {
      const r = sec.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) {
        return;
      }
      if (r.top < vh + 2600 && r.bottom > -1400) {
        if (_shouldDeferAbove(r.bottom, anchorCutoff)) {
          if (sec.dataset?.chunk) {
            prefetchSectionChunk(sec.dataset.chunk);
          }
        } else {
          secsToHyd.push(sec);
        }
      }
    });
    const vbsToMount = [];
    document.querySelectorAll('.vblock:not([data-vb-mounted])').forEach((vb) => {
      const r = vb.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) {
        return;
      }
      if (r.top < vh + 2200 && r.bottom > -1200) {
        if (_shouldDeferAbove(r.bottom, anchorCutoff)) {
          _prefetchVBlockPack(vb);
        } else {
          vbsToMount.push(vb);
        }
      }
    });
    const imgsToHyd = [];
    document
      .querySelectorAll(
        'img[data-mon]:not([data-hyd]),img[data-map]:not([data-hyd]),img[data-trspr]:not([data-hyd]),img[data-item]:not([data-hyd])',
      )
      .forEach((img) => {
        const r = img.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) {
          return;
        }
        if (r.top < vh + 900 && r.bottom > -600) {
          imgsToHyd.push(img);
        }
      });
    // Phase 2: Enqueue sections & vblocks into the frame-budgeted drainer instead of dumping all in 1 frame
    for (let i = 0; i < secsToHyd.length; i++) {
      _enqueueSectionHydrate(secsToHyd[i]);
    }
    for (let i = 0; i < vbsToMount.length; i++) {
      _prefetchVBlockPack(vbsToMount[i]);
      _enqueueVBlockMount(vbsToMount[i]);
    }
    for (let i = 0; i < imgsToHyd.length; i++) {
      _hydrateImgEl(imgsToHyd[i]);
    }
    _schedEvictVBlocks();
  }
  function _cancelAnchorAdjust() {
    // Do not cancel the only pending landing while the page is still hidden.
    if (_isBootHydrating) return;
    releaseChapters();
    _anchorJumpToken++;
    _activeAnchor = null;
    if (_isAnchorScrolling) {
      _isAnchorScrolling = false;
      requestAnimationFrame(_flushVisibleLazy);
    }
  }
  ['wheel', 'touchstart', 'touchmove', 'pointerdown', 'mousedown'].forEach((ev) => {
    window.addEventListener(ev, _cancelAnchorAdjust, { passive: true });
  });
  window.addEventListener(
    'keydown',
    (e) => {
      if (['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' '].includes(e.key)) {
        _cancelAnchorAdjust();
      }
    },
    { passive: true },
  );

  // End / Cmd+↓: the page bottom is a moving target while the last lazy sections, virtual blocks & images
  // Stream in, so the native jump lands mid-page on first load. Hydrate the tail and keep re-pinning to the
  // Real bottom until the height settles (or the user scrolls away).
  let _endPinToken = 0;
  function _isEditableTarget(t) {
    return Boolean(t?.closest?.('input, textarea, select, [contenteditable=""], [contenteditable="true"]'));
  }
  function _anyOverlayOpen() {
    return Boolean(document.querySelector('.is-open[class*="modal"], dialog[open], [aria-modal="true"]:not([hidden])'));
  }
  function _pageMaxScrollY() {
    const se = document.scrollingElement || document.documentElement;
    return Math.max(0, se.scrollHeight - window.innerHeight);
  }
  function jumpToPageEnd() {
    const token = ++_endPinToken;
    _cancelAnchorAdjust();
    const view = document.documentElement.dataset.view || 'guide';
    const root = document.getElementById(view === 'ref' ? 'view-ref' : 'view-guide') || document;
    const secs = [...root.querySelectorAll('section.lazy-sec')].filter((s) => {
      const r = s.getBoundingClientRect();
      return r.width > 0 || r.height > 0;
    });
    const tail = secs.slice(-2);
    tail.forEach((s) => {
      hydrateSection(s, { skipAnchor: true, force: true });
    });
    const pin = () => {
      if (token !== _endPinToken) {
        return;
      }
      const y = _pageMaxScrollY();
      if (Math.abs((window.scrollY || 0) - y) >= 1) {
        window.scrollTo({ top: y, behavior: 'instant' });
      }
      _lastScrollY = window.scrollY || y;
      _lastScrollTs = performance.now();
    };
    pin();
    // Mount the last virtual blocks of the tail section so their real heights replace the skeleton estimates
    const last = tail.at(-1);
    if (last) {
      const vbs = last.querySelectorAll('.vblock[data-vb]');
      for (let i = Math.max(0, vbs.length - 2); i < vbs.length; i++) {
        _mountVBlock(vbs[i], { skipAnchor: true, force: true });
      }
    }
    let lastH = -1;
    let stableSince = performance.now();
    const deadline = performance.now() + 6000;
    const stop = () => {
      if (token === _endPinToken) {
        _endPinToken++;
      }
      ['wheel', 'touchstart', 'pointerdown'].forEach((ev) => {
        window.removeEventListener(ev, stop, { passive: true });
      });
      window.removeEventListener('keydown', onKey, true);
    };
    const onKey = (ev) => {
      if (ev.key !== 'End') {
        stop();
      }
    };
    ['wheel', 'touchstart', 'pointerdown'].forEach((ev) => {
      window.addEventListener(ev, stop, { passive: true });
    });
    window.addEventListener('keydown', onKey, true);
    const tick = () => {
      if (token !== _endPinToken) {
        return;
      }
      const now = performance.now();
      const h = (document.scrollingElement || document.documentElement).scrollHeight;
      if (h !== lastH) {
        lastH = h;
        stableSince = now;
      }
      pin();
      if (now > deadline || now - stableSince > 900) {
        stop();
        return;
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
  window.addEventListener('keydown', (e) => {
    if (e.defaultPrevented || e.altKey || e.shiftKey) {
      return;
    }
    const isEnd = e.key === 'End' && !e.metaKey && !e.ctrlKey;
    const isCmdDown = e.key === 'ArrowDown' && (e.metaKey || e.ctrlKey);
    if (!isEnd && !isCmdDown) {
      return;
    }
    const v = document.documentElement.dataset.view || 'guide';
    if (v !== 'guide' && v !== 'ref') {
      return;
    }
    if (_isEditableTarget(e.target) || _anyOverlayOpen()) {
      return;
    }
    e.preventDefault();
    jumpToPageEnd();
  });

  // Lazy Section, Details & Season <template> Hydration Engine (95% smaller live DOM on boot!)
  function _syncTrkRoot(root) {
    if (!root || typeof applyTrkToEl !== 'function' || typeof isTrk !== 'function') {
      return;
    }
    root.querySelectorAll('.trk-cb[data-trk]').forEach((cb) => {
      applyTrkToEl(cb, isTrk(cb.dataset.trk));
    });
    if (typeof syncTrkGroups === 'function') {
      syncTrkGroups(root);
    }
  }
  function _finishHydrateSection(sec, frag, blocks, packs, opts) {
    if (!coreReady && frag.querySelector('[data-gym-layout]')) {
      return ensureCoreLoaded().then(() => {
        if (!sec.classList.contains('lazy-sec') || (opts?.current && !opts.current())) return false;
        return _finishHydrateSection(sec, frag, blocks, packs, opts);
      });
    }
    const skipAnchor = _suppressAboveAnchor || opts?.skipAnchor;
    const rectBefore = sec.getBoundingClientRect();
    const anchorCutoff = getTopbarHeight();
    const strictlyAbove = !skipAnchor && rectBefore.bottom <= anchorCutoff;
    let anchorEl = null;
    let prevAnchorTop = null;
    if (strictlyAbove) {
      let cand = sec.nextElementSibling;
      while (cand?.getBoundingClientRect().height === 0) {
        cand = cand.nextElementSibling;
      }
      if (cand) {
        anchorEl = cand;
        prevAnchorTop = cand.getBoundingClientRect().top;
      }
    }
    const skel = sec.querySelector(':scope > .sec-skel');
    if (skel) {
      if (_skelObs) {
        _skelObs.unobserve(skel);
      }
      skel.remove();
    }
    const loader = sec.querySelector(':scope > .sec-chunk-loading');
    if (loader) {
      loader.remove();
    }
    sec.removeAttribute('aria-busy');
    if (sec.id) {
      if (Array.isArray(blocks) && blocks.length > 0) {
        _sectionBlocks[sec.id] = [...blocks];
        if (blocks[0] && !opts?.intent) {
          _preloadMapsInHtml(blocks[0]);
        }
        if (blocks[1] && !opts?.intent) {
          _preloadMapsInHtml(blocks[1]);
        }
      }
      if (Array.isArray(packs) && packs.length > 0) {
        _sectionPacks[sec.id] = packs;
        for (let pi = 0; pi < packs.length; pi++) {
          _packUrlToMeta[packs[pi].url] = { secId: sec.id, start: packs[pi].start, count: packs[pi].count };
        }
      }
    }
    replaceUiEmojisInNode(frag);
    _prehydrateFragment(frag);
    if (sec.id === 'app-grottos') addGrottoLinks(frag);
    // Chapter summaries and end-of-chapter teams live outside the card
    // slots. Resolve their local sprites before the first visible frame.
    if (guideMaps[sec.id] && isSpritePackReady()) hydrateImgsNow(frag);
    else if (opts?.intent || opts?.milestone || opts?.viewport) {
      frag.querySelectorAll('img[data-item]').forEach(_hydrateImgEl);
    }
    // The build measures the fully laid out chapter at both breakpoints.
    // Use its content hash so a new export falls back to its own estimates.
    const sizes = guideHeights[sec.dataset.chunk];
    if (sizes) {
      for (const slot of frag.querySelectorAll('.vblock[data-vb]')) {
        const index = Number(slot.dataset.vb) + 1;
        slot.style.setProperty('--vb-desktop', sizes[0][index] + 'px');
        slot.style.setProperty('--vb-mobile', sizes[1][index] + 'px');
        slot.style.minHeight = 'var(--vb-size)';
      }
    }
    sec.append(frag);
    guidePages?.divide(sec);
    sec.classList.remove('lazy-sec');
    viewportObserver?.unobserve(sec);
    if (_secObs) {
      _secObs.unobserve(sec);
    }
    delete sec.dataset.chunk;
    delete sec.dataset.chunkLoading;
    delete sec.dataset.chunkRetry;
    const prevSecTimer = _secRetryTimers.get(sec);
    if (prevSecTimer) {
      clearTimeout(prevSecTimer);
      _secRetryTimers.delete(sec);
    }
    _invalidateStkCache(sec);
    if (sec.id === 'type-chart-sec') {
      initTypeChart();
    }
    if (sec.id === 'app-tms') {
      sec.querySelectorAll('#tm-tbl tbody tr').forEach((tr) => {
        if (tr.id) {
          return;
        }
        const tmCell = tr.querySelector('[data-item-link]');
        const anc = resolveTmAnchor(tmCell?.dataset?.itemLink || tr.dataset.q || tr.textContent || '');
        if (anc) {
          tr.id = anc;
        }
      });
    } else if (sec.id === 'app-moves') {
      sec.querySelectorAll('#mv-tbl tbody tr').forEach((tr) => {
        if (tr.id) {
          return;
        }
        const mvEl = tr.querySelector('[data-move-link]');
        if (mvEl?.dataset?.moveLink) {
          tr.id = 'mv-' + mvEl.dataset.moveLink;
        }
      });
    } else if (sec.id === 'app-parity-ref') {
      sec.querySelectorAll('#wh-tbody tr').forEach((tr) => {
        if (tr.id) {
          return;
        }
        const itEl = tr.querySelector('[data-item-link]');
        if (itEl?.dataset?.itemLink) {
          tr.id = 'wh-' + itEl.dataset.itemLink;
        }
      });
    } else if (sec.id === 'ch-3') {
      const p1 = sec.querySelector('[data-cid="P1"][onclick*="app-legends"]');
      if (p1) {
        p1.setAttribute('onclick', "scrollToMapTarget('leg-494-0')");
      }
    }
    // Phase 1: Pure layout reads  -  find which .vblock slots are near viewport right now
    const vh = window.innerHeight || 900;
    const allVbs = [...sec.querySelectorAll('.vblock')];
    chapterSlots.set(sec, allVbs);
    if (guideMaps[sec.id]) for (const slot of allVbs) preparationObserver?.observe(slot);
    // One input event can cross multiple viewports. Prepare the first
    // incoming block in the same batch as its chapter shell.
    const lead =
      _isFastScrolling && rectBefore.top >= vh && !opts?.force ? Math.min(7200, Math.max(0, lastScrollDelta)) : 0;
    const vbToMount = [];
    const vbNearSkel = [];
    for (const vb of opts?.viewport ? [] : allVbs) {
      const vr = vb.getBoundingClientRect();
      if (_isFastScrolling && !opts?.force && (vr.top >= vh + lead || vr.bottom <= anchorCutoff)) {
        if (vr.top < vh + 1800 && vr.bottom > 0) _prefetchVBlockPack(vb);
        continue;
      }
      if ((vr.width > 0 || vr.height > 0) && vr.top < vh + Math.max(1800, lead) && vr.bottom > -800) {
        vbToMount.push(vb);
      } else if ((vr.width > 0 || vr.height > 0) && vr.top < vh + 2800 && vr.bottom > -2800) {
        vbNearSkel.push(vb);
      }
    }
    // Phase 2: Pure DOM writes  -  mount on-screen head immediately on forced jumps, otherwise stream via budget queue!
    const isImmediate = !opts?.viewport && Boolean(opts && (opts.force || opts.skipAnchor));
    for (let i = 0; i < vbToMount.length; i++) {
      if (isImmediate || i === 0 || (lead > 0 && i === 1)) {
        _mountVBlock(vbToMount[i], { skipAnchor: isImmediate });
      } else {
        _populateVBlockSkeleton(vbToMount[i]);
        _prefetchVBlockPack(vbToMount[i]);
        _enqueueVBlockMount(vbToMount[i]);
      }
    }
    for (let i = 0; i < vbNearSkel.length; i++) {
      _populateVBlockSkeleton(vbNearSkel[i]);
    }
    // Observe EVERY unmounted .vblock (including async/queued vbToMount) so none can ever be orphaned
    for (let i = 0; i < allVbs.length; i++) {
      const vb = allVbs[i];
      if (vb.dataset.vbMounted === '1') {
        continue;
      }
      if (vb instanceof Element) {
        viewportObserver?.observe(vb);
      }
      if (_vbObs) {
        _vbObs.observe(vb);
      }
      if (_skelObs && !guideMaps[sec.id]) {
        _skelObs.observe(vb);
      }
    }
    if (!_pinActiveAnchor() && anchorEl && prevAnchorTop !== null) {
      const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
      if (Math.abs(residual) > 1) {
        window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
        _lastScrollY = window.scrollY || window.pageYOffset || 0;
        _lastScrollTs = performance.now();
      }
    }
    observeLazyImgs(sec);
    if (typeof applyDiffScaling === 'function') {
      if (getDiffMult() !== 0 && !trMonsReady) {
        ensureTrMonsLoaded()
          .then(() => {
            applyDiffScaling(sec);
          })
          .catch(() => {});
      } else {
        applyDiffScaling(sec);
      }
    }
    if (typeof applyGuideSeason === 'function' && _guideSeason !== 0) {
      applyGuideSeason(sec);
    }
    if (isImmediate) {
      _syncTrkRoot(sec);
      if (typeof syncBadgeBars === 'function') {
        syncBadgeBars();
      }
      if (typeof syncScrollEdgeFades === 'function') {
        syncScrollEdgeFades(sec);
      }
      if (!_isBootHydrating && window._refreshJourneyBar) {
        window._refreshJourneyBar();
      }
      _schedEvictVBlocks();
    } else {
      // Defer non-critical tracker/fade layout reads to next frame
      requestAnimationFrame(() => {
        _syncTrkRoot(sec);
        if (typeof syncBadgeBars === 'function') {
          syncBadgeBars();
        }
        if (typeof syncScrollEdgeFades === 'function') {
          syncScrollEdgeFades(sec);
        }
        if (!opts?.intent && !_isFastScrolling && !_isBootHydrating && window._refreshJourneyBar) {
          window._refreshJourneyBar();
        }
        _schedEvictVBlocks();
      });
    }
    return true;
  }
  async function hydrateSection(sec, opts) {
    if (!sec) {
      return false;
    }
    const force = Boolean(opts && (opts.skipAnchor || opts.force));
    // Only the frame scheduler can hydrate while flinging.
    if (_isFastScrolling && !force && !opts?.fromDrain) {
      if (sec.dataset?.chunk) {
        prefetchSectionChunk(sec.dataset.chunk);
      }
      _enqueueSectionHydrate(sec);
      return false;
    }
    const tpl = sec.querySelector(':scope > template.sec-tpl');
    if (tpl) {
      const frag = tpl.content.cloneNode(true);
      tpl.remove();
      return _finishHydrateSection(sec, frag, [], [], opts);
    }
    const chunkUrl = sec.dataset?.chunk;
    if (!chunkUrl) {
      return false;
    }
    // Zero-latency synchronous path when chunk is already prefetched in RAM!
    const cached = getCachedSectionChunkSync(chunkUrl);
    if (cached !== null) {
      const tmp = document.createElement('template');
      tmp.innerHTML = replaceUiEmojis(cached.shell || '');
      return _finishHydrateSection(sec, tmp.content, cached.blocks || [], cached.packs || [], opts);
    }
    if (!sec.dataset.chunkLoading) {
      sec.dataset.chunkLoading = '1';
      sec.setAttribute('aria-busy', 'true');
      const prevErr = sec.querySelector(':scope > .sec-chunk-loading');
      if (prevErr) {
        prevErr.remove();
      }
    }
    return fetchSectionChunk(chunkUrl)
      .then((payload) => {
        if (!sec.dataset.chunk) {
          return true;
        }
        if (opts?.current && !opts.current()) {
          delete sec.dataset.chunkLoading;
          sec.removeAttribute('aria-busy');
          return false;
        }
        // If the user already moved past or isn't scrolling up into this section while it was downloading,
        // Keep the payload cached in RAM and do NOT dump DOM above them (prevents Safari tile blackouts!).
        if (!force) {
          const r = sec.getBoundingClientRect();
          if (_isFastScrolling && (r.top >= innerHeight || r.bottom < -sectionMargin)) {
            delete sec.dataset.chunkLoading;
            sec.removeAttribute('aria-busy');
            _enqueueSectionHydrate(sec);
            return false;
          }
          const anchorCutoff = getTopbarHeight();
          if (r.height > 0 && (r.bottom < -sectionMargin || _shouldDeferAbove(r.bottom, anchorCutoff))) {
            delete sec.dataset.chunkLoading;
            sec.removeAttribute('aria-busy');
            if (_secObs) {
              _secObs.observe(sec);
            }
            return false;
          }
        }
        const tmp = document.createElement('template');
        tmp.innerHTML = replaceUiEmojis(payload.shell || '');
        return _finishHydrateSection(
          sec,
          tmp.content,
          payload.blocks || [],
          payload.packs || [],
          opts || { skipAnchor: false },
        );
      })
      .catch((error) => {
        delete sec.dataset.chunkLoading;
        sec.removeAttribute('aria-busy');
        if (opts?.current && !opts.current()) return false;
        if (error?.isStaleAsset) {
          if (_triggerStaleAssetReload()) {
            throw error;
          }
        } else if (!force) {
          const attempt = Number(sec.dataset.chunkRetry || '0');
          const delay =
            typeof navigator === 'undefined' || navigator.onLine !== false ? computeRetryDelayMs(attempt) : null;
          if (delay !== null && sec.isConnected && sec.classList.contains('lazy-sec')) {
            sec.dataset.chunkRetry = String(attempt + 1);
            const prevTimer = _secRetryTimers.get(sec);
            if (prevTimer) {
              clearTimeout(prevTimer);
            }
            const tid = setTimeout(() => {
              _secRetryTimers.delete(sec);
              if (!sec.isConnected || !sec.classList.contains('lazy-sec') || sec.dataset.chunkLoading === '1') {
                return;
              }
              const r = sec.getBoundingClientRect();
              const vh = window.innerHeight || 900;
              if ((r.width > 0 || r.height > 0) && r.top < vh + 2600 && r.bottom > -1400) {
                hydrateSection(sec).catch(() => {});
              }
            }, delay);
            _secRetryTimers.set(sec, tid);
            return false;
          }
        }
        let ld = sec.querySelector(':scope > .sec-chunk-loading');
        if (!ld) {
          ld = document.createElement('button');
          ld.type = 'button';
          ld.className = 'sec-chunk-loading is-error';
          const skel = sec.querySelector(':scope > .sec-skel');
          if (skel) {
            sec.insertBefore(ld, skel);
          } else {
            sec.appendChild(ld);
          }
        }
        if (error?.isStaleAsset) {
          ld.textContent = 'Guide updated  -  tap to reload.';
          ld.onclick = () => {
            _clearCachedIndexAndReload();
          };
        } else {
          ld.textContent = 'Failed to load section  -  tap to retry.';
          ld.onclick = () => {
            ld.remove();
            delete sec.dataset.chunkRetry;
            hydrateSection(sec, { force: true }).catch(() => {});
          };
        }
        throw error;
      });
  }
  // Reserve the old chapter footprint while resolving a backward jump.
  // Its children can be measured offscreen without moving the outgoing page.
  const reservedChapters = new Map();
  function reserveChapter(sec, reservations = reservedChapters) {
    if (!sec || reservations.has(sec) || _isBootHydrating || appState.view !== 'guide') return;
    const rect = sec.getBoundingClientRect();
    if (rect.bottom > 0 || !rect.height || !sec.matches('section.chapter')) return;
    reservations.set(sec, { height: sec.style.height, overflow: sec.style.overflow });
    sec.style.height = rect.height + 'px';
    sec.style.overflow = 'clip';
  }
  function releaseChapters() {
    for (const [chapter, style] of reservedChapters) Object.assign(chapter.style, style);
    reservedChapters.clear();
  }
  async function ensureTargetHydratedAsync(id, jumpToken) {
    if (!id) {
      return null;
    }
    let el = document.querySelector(`#${id}`);
    if (el) {
      if (el.classList && el.classList.contains('lazy-sec')) {
        await hydrateSection(el, { skipAnchor: true, force: true });
      }
      const det = el.closest && el.closest('details.rt-details');
      if (det) {
        hydrateDetails(det);
      }
      return el;
    }
    el = ensureTargetHydrated(id);
    if (el) {
      return el;
    }
    const map = await ensureIdMapLoaded();
    const loc = map[id];
    if (loc) {
      const parts = String(loc).split(':');
      const secId = parts[0];
      const vbStr = parts.length > 1 ? parts[1] : null;
      const sec = document.querySelector(`#${secId}`);
      if (jumpToken === _anchorJumpToken) reserveChapter(sec);
      if (sec && sec.classList.contains('lazy-sec')) {
        await hydrateSection(sec, { skipAnchor: true, force: true });
      }
      if (sec && vbStr !== null) {
        const vb = sec.querySelector(`.vblock[data-vb="${vbStr}"]`);
        if (vb) {
          await _mountVBlock(vb, { skipAnchor: true, force: true });
        }
      }
      el = ensureTargetHydrated(id);
      if (el) {
        return el;
      }
      // Id map still points here after a card rename/merge — land on the chapter
      // instead of leaving the Safari page strip on the cover.
      if (sec) {
        return sec;
      }
    }
    return null;
  }
  function hydrateDetails(det) {
    if (!det) {
      return false;
    }
    const tpl = det.querySelector(':scope > template.rt-tpl');
    if (!tpl) {
      return false;
    }
    const frag = tpl.content.cloneNode(true);
    replaceUiEmojisInNode(frag);
    det.append(frag);
    tpl.remove();
    _upgradeAtlasChrome(det);
    observeLazyImgs(det);
    _syncTrkRoot(det);
    if (typeof applyDiffScaling === 'function') {
      applyDiffScaling(det);
    }
    if (typeof applyGuideSeason === 'function') {
      applyGuideSeason(det);
    }
    if (typeof syncScrollEdgeFades === 'function') {
      syncScrollEdgeFades(det);
    }
    return true;
  }
  function ensureTargetHydrated(id, milestone = false) {
    if (!id) {
      return null;
    }
    let el = document.querySelector(`#${id}`);
    if (el) {
      if (el.classList?.contains('lazy-sec') && !(milestone && el.dataset.chunk)) {
        hydrateSection(el);
      }
      const det = el.closest('details.rt-details');
      if (det) {
        hydrateDetails(det);
      }
      return el;
    }
    // Check deferred section templates first
    const secTpls = document.querySelectorAll('section.lazy-sec > template.sec-tpl');
    for (const tpl of secTpls) {
      if (tpl.content.getElementById && tpl.content.querySelector(`#${id}`)) {
        hydrateSection(tpl.parentElement);
        el = document.querySelector(`#${id}`);
        if (el) {
          return el;
        }
      }
      // Also check nested route-trainer templates inside deferred chapters
      const subTpls = tpl.content.querySelectorAll('details.rt-details > template.rt-tpl');
      for (const st of subTpls) {
        if (st.content.getElementById && st.content.querySelector(`#${id}`)) {
          hydrateSection(tpl.parentElement);
          const det = document.getElementById(st.parentElement.id);
          if (det) {
            hydrateDetails(det);
            det.open = true;
          }
          return document.querySelector(`#${id}`);
        }
      }
    }
    // Check route-trainer templates inside already-hydrated chapters
    const rtTpls = document.querySelectorAll('details.rt-details > template.rt-tpl');
    for (const st of rtTpls) {
      if (st.content.getElementById && st.content.querySelector(`#${id}`)) {
        const det = st.parentElement;
        hydrateDetails(det);
        det.open = true;
        return document.querySelector(`#${id}`);
      }
    }
    return null;
  }

  function _computeAnchorY(el, opts) {
    const hdr = getStickyHeaderOffset(el);
    const botPad = getScrollBottomPad();
    const vh = window.innerHeight || 900;
    const r = el.getBoundingClientRect();
    const docTop = r.top + (window.scrollY || window.pageYOffset || 0);
    const visH = Math.max(160, vh - hdr - botPad);
    let y = docTop - hdr;
    if (opts?.centerIfSmall && r.height > 0 && r.height < visH * 0.65) {
      const extra = Math.min(Math.round((visH - r.height) * 0.35), 160);
      y = docTop - (hdr + extra);
    }
    if (r.height > 0 && r.height <= visH) {
      const minYForBottom = docTop + r.height - (vh - botPad);
      if (y < minYForBottom) {
        y = minYForBottom;
      }
    }
    const maxYForHeader = docTop - hdr;
    if (y > maxYForHeader) {
      y = maxYForHeader;
    }
    const maxY = Math.max(0, (document.documentElement.scrollHeight || 0) - vh);
    return Math.max(0, Math.min(maxY, Math.round(y)));
  }

  // Resolve the viewport against real block heights before revealing a jump.
  // A chapter shell can expand into several blocks and change which of them
  // contains the requested fraction. Re-measure after each batch, never
  // scroll to an intermediate estimate, and try a failed slot only once.
  const prepareGuideLanding = Effect.fn('guide.prepareLanding')(function* (resolveY, current) {
    const attempted = new Set();
    const decoded = new WeakSet();
    const root = document.querySelector('#view-guide');
    if (!root) return null;
    while (current()) {
      const y = resolveY();
      if (y == null) return null;
      const top = y - window.scrollY;
      const bottom = top + window.innerHeight;
      const visibleTop = top + getTopbarHeight();
      // Only block the jump on visible content. The observer/scheduler
      // handles overscan after the destination has been committed.
      const pending = [];
      const nearby = [];
      for (const section of root.querySelectorAll('section.chapter, section.lazy-sec, section.appendix')) {
        const rect = section.getBoundingClientRect();
        if (!rect.height || rect.bottom <= visibleTop || rect.top >= bottom) continue;
        if (section.classList.contains('lazy-sec')) {
          if (!attempted.has(section)) pending.push(section);
          continue;
        }
        nearby.push(section);
        for (const block of section.querySelectorAll('.vblock:not([data-vb-mounted])')) {
          if (attempted.has(block)) continue;
          const box = block.getBoundingClientRect();
          if (box.height && box.bottom > visibleTop && box.top < bottom) pending.push(block);
        }
      }
      if (pending.length) {
        yield* Effect.forEach(
          pending,
          (slot) =>
            optional(async () => {
              if (!current()) return false;
              if (reservedChapters.size) reserveChapter(slot.closest('section.chapter'));
              attempted.add(slot);
              return slot.classList.contains('lazy-sec')
                ? hydrateSection(slot, { force: true })
                : _mountVBlock(slot, { force: true });
            }),
          { concurrency: 4, discard: true },
        );
        continue;
      }

      // Decode only artwork at the landing, leaving offscreen assets lazy.
      const visibleImages = [];
      for (const section of nearby) {
        // Read every rect before changing any sources or loading attributes.
        for (const img of section.querySelectorAll('img')) {
          if (decoded.has(img)) continue;
          const box = img.getBoundingClientRect();
          if (box.height && box.bottom > visibleTop && box.top < bottom) visibleImages.push(img);
        }
      }
      const artwork = [];
      for (const img of visibleImages) {
        if (img.matches('[data-map],[data-mon],[data-trspr],[data-item]')) _hydrateImgEl(img);
        if (!img.currentSrc && !img.getAttribute('src')) continue;
        decoded.add(img);
        if (img.complete && img.naturalWidth) continue;
        img.loading = 'eager';
        artwork.push(img);
      }
      if (artwork.length) {
        // Intrinsic dimensions keep slow or offline artwork from blocking navigation.
        yield* Effect.forEach(artwork, (img) => optional(() => img.decode()), { concurrency: 6, discard: true }).pipe(
          Effect.timeoutOrElse({ duration: 100, orElse: () => Effect.void }),
        );
      }
      // Decoding and mounting neighboring blocks can move a proportional
      // track destination into another block. Validate the new viewport first.
      if (!current()) return null;
      const finalY = resolveY();
      if (finalY === y) return y;
    }
    return null;
  });

  function selectGuidePage(id, target, opts) {
    if (!guidePages) return;
    const next = guidePages.resolve(id, target);
    if (next < 0 || next === guidePages.index) return;
    const outgoing = document.querySelector('#view-guide > .chapter[data-page-active]');
    const mounted = outgoing ? [..._mountedVBlocks].filter((slot) => outgoing.contains(slot)) : [];
    const heights = mounted.map((slot) => slot.getBoundingClientRect().height);
    guidePages.select(next);
    // Warm only this page's text packs after the first paint. A later
    // selection stops the queue without delaying a visible request.
    const chapter = document.querySelector('#view-guide > .chapter[data-page-active]');
    if (chapter) setTimeout(() => warmPageText(chapter, next), 120);
    _activeAnchor = null;
    viewportRevision++;
    _endPinToken++;
    for (const [i, slot] of mounted.entries()) {
      if (!slot.getClientRects().length && heights[i]) _evictVBlock(slot, heights[i], null);
    }
    // Use the same sticky-header offset as the final landing before the
    // browser paints this page. Decoding its artwork can span several frames.
    syncHeaderOffsetVar();
    const top = target?.getClientRects().length ? _computeAnchorY(target, opts) : 0;
    window.scrollTo({ top, behavior: 'instant' });
    window._refreshJourneyBar?.(true, true);
  }
  function scrollToAnchor(targetOrId, opts) {
    const o = opts || {};
    if (typeof targetOrId === 'string') releaseChapters();
    const id = typeof targetOrId === 'string' ? targetOrId.replace(/^#/, '') : targetOrId?.id ? targetOrId.id : '';
    const curView = document.documentElement.dataset.view || 'guide';
    const targetView = typeof viewForAnchor === 'function' ? viewForAnchor(id) : id === 'vol2-dex' ? 'dex' : 'guide';
    if (targetView === 'dex') {
      setGuideView('dex');
      return true;
    }
    if (targetView === 'ref') {
      const targetRefPage = resolveRefPageId(id, getIdMapSync());
      const needsRefSwitch =
        curView !== 'ref' || appState.activeRefPage !== targetRefPage || id === 'vol-ref' || id === 'view-ref';
      if (needsRefSwitch) {
        setGuideView('ref', id === 'vol-ref' || id === 'view-ref' ? '' : id);
        return true;
      }
      if (id === targetRefPage) {
        window.scrollTo({ top: 0, behavior: o.behavior === 'instant' ? 'instant' : 'smooth' });
        return true;
      }
      _ensureTargetVisibleInRef(id);
      if (id.startsWith('tutor-') || id.startsWith('fac-')) {
        window.dispatchEvent(new CustomEvent('bb2:ref-subtarget', { detail: { id } }));
        if (o.updateHash) {
          try {
            writeRoute(
              { view: 'ref', page: resolveRefPageId(id, getIdMapSync()) || appState.activeRefPage, anchor: id },
              { replace: false },
            );
          } catch {}
        }
        return true;
      }
    }
    if (targetView === 'profile') {
      const targetTool = resolveToolPageId(id);
      if (curView !== 'profile' || appState.activeToolPage !== targetTool) {
        setGuideView('profile', targetTool);
        return true;
      }
      window.scrollTo({ top: 0, behavior: o.behavior === 'instant' ? 'instant' : 'smooth' });
      return true;
    }
    if (targetView !== curView) {
      const topTarget = id === 'view-guide' || id === 'top' ? 'top' : id === 'vol-ref' || id === 'view-ref' ? '' : id;
      setGuideView(targetView, topTarget);
      return true;
    }
    if (curView === 'guide' && (id === 'top' || id === 'view-guide' || id === 'guide-end')) {
      selectGuidePage(id);
    }
    if (id === 'view-guide' || id === 'view-ref' || id === 'vol-ref' || id === 'top') {
      _anchorJumpToken++;
      _isAnchorScrolling = false;
      _scrollDir = 0;
      const curTopY = window.scrollY || window.pageYOffset || 0;
      const topBeh =
        o.behavior === 'instant' || curTopY > window.innerHeight * 2.5 ? 'instant' : o.behavior || 'smooth';
      window.scrollTo({ top: 0, behavior: topBeh });
      if (topBeh === 'instant') {
        document.documentElement.scrollTop = 0;
        document.body.scrollTop = 0;
      }
      _lastScrollY = 0;
      _lastScrollTs = performance.now();
      if (o.updateHash && id) {
        try {
          if (id === 'view-guide' || id === 'top') {
            writeRoute({ view: 'guide' }, { replace: false });
          } else {
            writeRoute({ view: 'guide', anchor: id }, { replace: false });
          }
        } catch {}
      }
      if (window._refreshJourneyBar) {
        window._refreshJourneyBar(topBeh === 'instant');
      }
      return true;
    }
    if (id === 'guide-end') {
      const isBoot = Boolean(o.isBoot || _isBootHydrating);
      _anchorJumpToken++;
      _isAnchorScrolling = false;
      _scrollDir = 0;
      _suppressAboveAnchor = true;
      const ch13 = document.querySelector('#ch-13');
      if (ch13 && ch13.classList.contains('lazy-sec') && ch13.dataset?.chunk) {
        _suppressAboveAnchor = false;
        hydrateSection(ch13, { skipAnchor: true, force: true })
          .then(() => scrollToAnchor('guide-end', o))
          .catch(() => {
            if (isBoot) {
              _finishBootHashReveal();
            }
          });
        return true;
      }
      if (ch13 && ch13.classList.contains('lazy-sec')) {
        hydrateSection(ch13, { skipAnchor: true, force: true });
      }
      _suppressAboveAnchor = false;
      const vh = window.innerHeight || 900;
      const maxY = Math.max(0, (document.documentElement.scrollHeight || document.body.scrollHeight || 0) - vh);
      const curY = window.scrollY || window.pageYOffset || 0;
      const endBeh = o.behavior === 'instant' || Math.abs(maxY - curY) > vh * 2.5 ? 'instant' : o.behavior || 'smooth';
      window.scrollTo({ top: maxY, behavior: endBeh });
      if (endBeh === 'instant') {
        document.documentElement.scrollTop = maxY;
        document.body.scrollTop = maxY;
      }
      _lastScrollY = maxY;
      _lastScrollTs = performance.now();
      if (o.updateHash) {
        try {
          writeRoute({ view: 'guide', anchor: 'guide-end' }, { replace: false });
        } catch {}
      }
      if (isBoot) {
        _finishBootHashReveal();
      } else {
        requestAnimationFrame(() => {
          _flushVisibleLazy();
          if (window._refreshJourneyBar) {
            window._refreshJourneyBar();
          }
        });
      }
      return true;
    }
    const isBoot = Boolean(o.isBoot || _isBootHydrating);
    const token = ++_anchorJumpToken;
    _suppressAboveAnchor = true;
    // The forced path below owns lazy chapter loading and backward reservation.
    let el = typeof targetOrId === 'string' ? ensureTargetHydrated(id, o.milestone) : targetOrId;
    if (!el && typeof targetOrId === 'string' && id) {
      _suppressAboveAnchor = false;
      ensureTargetHydratedAsync(id, token)
        .then((found) => {
          if (!found && token === _anchorJumpToken) releaseChapters();
          if (found && token === _anchorJumpToken) {
            scrollToAnchor(found, o);
          } else if (isBoot && token === _anchorJumpToken) {
            _finishBootHashReveal();
          }
        })
        .catch(() => {
          if (token === _anchorJumpToken) releaseChapters();
          if (isBoot && token === _anchorJumpToken) {
            _finishBootHashReveal();
          }
        });
      return true;
    }
    if (!el) {
      _suppressAboveAnchor = false;
      if (isBoot && token === _anchorJumpToken) {
        _finishBootHashReveal();
      }
      return false;
    }
    if (el.classList?.contains('lazy-sec') && el.dataset?.chunk) {
      _suppressAboveAnchor = false;
      reserveChapter(el);
      hydrateSection(el, {
        skipAnchor: isBoot,
        force: true,
        milestone: o.milestone,
        current: guidePages ? () => token === _anchorJumpToken : undefined,
      })
        .then(() => {
          if (token === _anchorJumpToken) {
            scrollToAnchor(el, o);
          }
        })
        .catch(() => {
          if (token === _anchorJumpToken) {
            releaseChapters();
            // Show the chapter's retry control if its request failed.
            if (curView === 'guide') selectGuidePage(id, el);
          }
          if (isBoot && token === _anchorJumpToken) {
            _finishBootHashReveal();
          }
        });
      return true;
    }
    // A chapter shell can arrive before its opening cards. Prepare them in
    // the hidden chapter so switching pages never exposes that empty slot.
    if (guidePages && curView === 'guide' && !o.openingReady && el.matches('.chapter:not([data-page-active])')) {
      const first = el.querySelector(':scope > .vblock:not([data-page-tail])');
      if (first && !first.dataset.vbMounted) {
        _suppressAboveAnchor = false;
        const current = () => token === _anchorJumpToken && el.isConnected && appState.view === 'guide';
        const resume = () => {
          if (current()) scrollToAnchor(el, { ...o, openingReady: true });
        };
        Promise.resolve(_mountVBlock(first, { force: true, skipAnchor: true, current })).then(resume, resume);
        return true;
      }
    }
    // Keep the outgoing page visible until the destination chapter has loaded.
    if (curView === 'guide' && guidePages && !o.landingReady) selectGuidePage(id, el, o);
    // Open any enclosing <details> (e.g., route trainers or collapsed sections)
    let p = el.parentElement;
    while (p) {
      if (p.tagName === 'DETAILS') {
        if (p.classList.contains('rt-details')) {
          hydrateDetails(p);
        }
        if (!p.open) {
          p.open = true;
        }
      }
      p = p.parentElement;
    }
    const hostSec = el.closest('section.chapter, section.appendix');
    if (curView === 'guide' && hostSec) {
      _suppressAboveAnchor = false;
      syncHeaderOffsetVar();
      if (!o.landingReady) {
        const current = () => token === _anchorJumpToken && el.isConnected && appState.view === 'guide';
        // A distant warp target is still offscreen while its neighbors load.
        // Keep eviction from removing it before the scroll can commit.
        pendingLandingToken = token;
        void Effect.runPromise(prepareGuideLanding(() => _computeAnchorY(el, o), current))
          .then((y) => {
            if (!current()) return;
            if (y != null) scrollToAnchor(el, { ...o, landingReady: true });
            else if (isBoot) _finishBootHashReveal();
          })
          .catch(() => {
            if (current()) scrollToAnchor(el, { ...o, landingReady: true });
          })
          .finally(() => {
            if (token === _anchorJumpToken) releaseChapters();
            if (pendingLandingToken === token) pendingLandingToken = null;
          });
        return true;
      }
    } else {
      el = _stabilizeAnchorTarget(el) || el;
      _suppressAboveAnchor = false;
      syncHeaderOffsetVar();
    }
    releaseChapters();
    const y0 = _computeAnchorY(el, o);
    const curStartY = window.scrollY || window.pageYOffset || 0;
    const dist = Math.abs(y0 - curStartY);
    // Use instant jump for chapter/section jumps or long distances so lazy block hydration mid-flight cannot shift smooth-scroll destination
    const isChapterJump = Boolean(
      id &&
      (id.startsWith('ch-') ||
        id.startsWith('app-') ||
        id.startsWith('boss-') ||
        id === 'unova-backtracking' ||
        id === 'toc' ||
        id === 'trainers-school' ||
        id === 'type-chart-sec'),
    );
    const behavior =
      scrollBehavior() === 'instant' || o.behavior === 'instant' || isChapterJump || dist > window.innerHeight * 1.2
        ? 'instant'
        : o.behavior || 'smooth';
    // A fractional change above a deep link can round to a whole pixel of
    // native scroll adjustment. Let only the guide pin the initial landing.
    const awaitingReveal = isBoot && _isBootHydrating;
    if (awaitingReveal) document.documentElement.classList.add('[overflow-anchor:none]');
    _activeAnchor = { el, opts: o, token, isBoot, until: awaitingReveal ? Infinity : performance.now() + anchorHoldMs };
    if (o.milestone) {
      const anchor = _activeAnchor;
      anchor.painting = true;
      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          anchor.painting = false;
        }),
      );
    }
    _isAnchorScrolling = behavior === 'smooth';
    _scrollDir = 0;
    _scrollVelocity = 0;
    _setFastScrolling(false);
    if (el instanceof HTMLElement && o.updateHash && !document.querySelector('dialog:modal, #guide-modal[open]')) {
      if (el.tabIndex < 0) {
        el.tabIndex = -1;
      }
      el.focus({ preventScroll: true });
    }
    window.scrollTo({ top: y0, behavior });
    _lastScrollY = window.scrollY || window.pageYOffset || y0;
    _lastScrollTs = performance.now();
    if (o.updateHash && id) {
      try {
        const cv = document.documentElement.dataset.view || 'guide';
        // Hash-only URL sync  -  never View-Transition (would remorph after we already scrolled).
        if (cv === 'ref') {
          writeRoute(
            { view: 'ref', page: appState.activeRefPage || resolveRefPageId(id, getIdMapSync()), anchor: id },
            { replace: false, viewTransition: false },
          );
        } else {
          writeRoute({ view: 'guide', anchor: id }, { replace: false, viewTransition: false });
        }
      } catch {}
    }
    if (o.flashClass) {
      el.classList.remove(o.flashClass);
      void el.offsetWidth;
      el.classList.add(o.flashClass);
      setTimeout(() => el.classList.remove(o.flashClass), 1950);
    }
    // The permanent input listeners in _cancelAnchorAdjust invalidate this
    // token. Adding wheel/touch listeners for every jump makes WebKit rebuild
    // event regions across the entire guide before painting the destination.
    const verify = () => {
      if (token !== _anchorJumpToken || !el.isConnected) return;
      _isAnchorScrolling = false;
      syncHeaderOffsetVar();
      // Correct first (without flushing) so a lazy mount cannot invent a second jump.
      const desiredY = _anchorCorrectionY(el, o);
      if (desiredY != null) {
        window.scrollTo({ top: desiredY, behavior: 'instant' });
        _lastScrollY = window.scrollY || window.pageYOffset || desiredY;
        _lastScrollTs = performance.now();
      }
      // Flush after the quiet land; _activeAnchor + ANCHOR_PIN_EPS absorb small above-viewport mounts.
      _flushVisibleLazy();
      if (window._refreshJourneyBar) {
        window._refreshJourneyBar();
      }
    };
    if (behavior === 'instant') {
      if (isBoot) {
        // Keep the placeholder through the first scroll/layout cycle. Recheck
        // the destination after native fragment navigation and sticky layout.
        requestAnimationFrame(() => {
          requestAnimationFrame(() => {
            if (token !== _anchorJumpToken || !_isBootHydrating) return;
            syncHeaderOffsetVar();
            if (el.isConnected) window.scrollTo({ top: _computeAnchorY(el, o), behavior: 'instant' });
            _finishBootHashReveal();
          });
        });
      } else {
        if (!o.milestone) _pinActiveAnchor();
        // The scroll event can arrive a frame after a continuous guide jump.
        // Paged milestones already refresh the track in selectGuidePage.
        if (!o.milestone || !guidePages) window._refreshJourneyBar?.(true);
      }
      // One double-rAF check + one late catch  -  not a 3-beat jump cascade.
      requestAnimationFrame(() => {
        requestAnimationFrame(verify);
      });
      setTimeout(verify, 420);
    } else {
      let settled = false;
      const onEnd = () => {
        if (!settled) {
          settled = true;
          verify();
        }
      };
      if ('onscrollend' in window) {
        window.addEventListener('scrollend', onEnd, { once: true });
      }
      setTimeout(onEnd, 750);
    }
    return true;
  }

  const _secObs =
    'IntersectionObserver' in window
      ? new IntersectionObserver(
          (entries) => {
            if (_isAnchorScrolling || _isBootHydrating) {
              return;
            }
            const vh = window.innerHeight || 900;
            const anchorCutoff = getTopbarHeight();
            let prepared = false;
            for (const ent of entries) {
              if (!ent.isIntersecting) {
                continue;
              }
              const sec = ent.target;
              if (!sec.classList.contains('lazy-sec')) {
                _secObs.unobserve(sec);
                continue;
              }
              if (sec.dataset?.chunk) {
                prefetchSectionChunk(sec.dataset.chunk);
              }
              if (_shouldDeferAbove(ent.boundingClientRect.bottom, anchorCutoff)) {
                continue;
              }
              // The observer runs after layout. A large wheel delta can bring the
              // next chapter on screen before another queued frame gets to run.
              if (
                !prepared &&
                !skippingWindow() &&
                _isFastScrolling &&
                lastScrollDelta > vh &&
                ent.boundingClientRect.top >= vh &&
                ent.boundingClientRect.top < vh + lastScrollDelta &&
                sec.dataset.chunk &&
                getCachedSectionChunkSync(sec.dataset.chunk) !== null
              ) {
                prepared = true;
                hydrateSection(sec, { fromDrain: true }).catch(() => {});
                continue;
              }
              _enqueueSectionHydrate(sec);
            }
          },
          { rootMargin: `${sectionMargin}px 0px` },
        )
      : null;
  // Give the network a second input interval on large flings. Only warm
  // chapter data here, leaving the DOM and artwork to the nearer observers.
  const chapterWarmup =
    'IntersectionObserver' in window && !navigator.connection?.saveData
      ? new IntersectionObserver(
          (entries, observer) => {
            for (const { target, isIntersecting } of entries) {
              if (!isIntersecting) continue;
              if (target.dataset.chunk) {
                // A fast landing often skips the two inline blocks. Fetch
                // the next group with the shell, without constructing DOM.
                fetchSectionChunk(target.dataset.chunk)
                  .then(({ packs }) => {
                    const above = target.getBoundingClientRect().bottom <= 0;
                    const order = guideOrder[target.id];
                    if (order) {
                      for (const index of above ? order.slice(-3) : order.slice(0, 3)) {
                        warmArtwork(target.id, index);
                        const pack = packs?.find((p) => index >= p.start && index < p.start + p.count);
                        if (pack) prefetchBlockPack(pack.url);
                      }
                    }
                    const pack = above ? packs?.at(-1) : packs?.[0];
                    if (pack) prefetchBlockPack(pack.url);
                  })
                  .catch(() => {});
              }
              observer.unobserve(target);
            }
          },
          { rootMargin: '10000px 0px 24000px' },
        )
      : null;
  document.querySelectorAll('section.lazy-sec').forEach((sec) => {
    const sizes = guideHeights[sec.dataset.chunk];
    if (sizes) {
      sec.style.setProperty('--sec-h-d', sizes[0][0] + 'px');
      sec.style.setProperty('--sec-h-m', sizes[1][0] + 'px');
    }
    if (sec.id.startsWith('ch-')) chapterWarmup?.observe(sec);
    viewportObserver?.observe(sec);
    if (_secObs) {
      _secObs.observe(sec);
    } else {
      hydrateSection(sec);
    }
    const sk = sec.querySelector(':scope > .sec-skel');
    if (sk && _skelObs) {
      _skelObs.observe(sk);
    } else if (sk) {
      sk.innerHTML = buildSectionSkeletonHtml(sec.id);
    }
  });
  document.addEventListener(
    'toggle',
    (e) => {
      const det = e.target;
      if (det?.tagName === 'DETAILS' && det.open) {
        hydrateDetails(det);
      }
    },
    true,
  );
  observeLazyImgs(document);
  if (!_isBootHydrating) {
    const _bootVh = window.innerHeight || 900;
    const _bootImgs = document.querySelectorAll(
      '#view-guide img[data-mon],#view-guide img[data-map],#view-guide img[data-trspr],#view-guide img[data-item]',
    );
    for (let i = 0; i < _bootImgs.length; i++) {
      const r = _bootImgs[i].getBoundingClientRect();
      if (r.top < _bootVh + 600 && r.bottom > -200) {
        _hydrateImgEl(_bootImgs[i]);
      }
    }
  }

  // Interactive Full 3D Route, City & Dungeon Atlas Renderer (All 142 Maps Visible Directly On Page!)
  let atlasTip = null;
  function cleanPin(s) {
    return String(s || '')
      .replaceAll('Pokémon', 'Pokémon')
      .replaceAll('Pokémon', 'Pokémon')
      .replaceAll('♂', '♂')
      .replaceAll('♀', '♀');
  }
  function showAtlasTip(e, htmlStr) {
    if (!atlasTip) {
      atlasTip = document.getElementById('atlas-tip');
    }
    if (!atlasTip || !htmlStr) {
      return;
    }
    const tgt = e && (e.currentTarget || e.target);
    _atlasTipOwner = tgt?.closest ? tgt.closest('.atlas-pin, .al-dot-pin, .ak-row') || tgt : tgt;
    _bindAtlasTipGuards();
    if (tgt?.removeAttribute) {
      if (tgt.hasAttribute('title')) {
        tgt.removeAttribute('title');
      }
      const vp = tgt.closest?.('.atlas-viewport');
      if (vp?.hasAttribute('title')) {
        vp.removeAttribute('title');
      }
    }
    const am = document.querySelector('#atlas-modal');
    const host = am && am.classList.contains('is-open') ? am : document.body;
    if (atlasTip.parentNode !== host) {
      host.append(atlasTip);
    }
    atlasTip.innerHTML = replaceUiEmojis(htmlStr);
    atlasTip.style.left = '0px';
    atlasTip.style.top = '0px';
    atlasTip.style.display = 'block';
    moveAtlasTip(e);
  }
  document.addEventListener('focusin', (event) => {
    const pin = event.target;
    if (!pin.matches?.('.ap-warp:focus-visible')) return;
    const full = pin.getAttribute('aria-label');
    if (!full || full === pin.textContent) return;
    const rect = pin.getBoundingClientRect();
    showAtlasTip({ currentTarget: pin, clientX: rect.left, clientY: rect.bottom }, esc(full));
  });
  document.addEventListener('focusout', (event) => {
    if (event.target === _atlasTipOwner && event.target.matches?.('.ap-warp')) hideAtlasTip();
  });
  function moveAtlasTip(e) {
    if (!atlasTip) {
      atlasTip = document.getElementById('atlas-tip');
    }
    if (!atlasTip) {
      return;
    }
    if (atlasTip.style.display !== 'block') {
      return;
    }
    const pad = 14;
    let x = e.clientX + pad;
    let y = e.clientY + pad;
    const r = atlasTip.getBoundingClientRect();
    if (x + r.width > window.innerWidth - 10) {
      x = Math.max(8, e.clientX - r.width - pad);
    }
    if (y + r.height > window.innerHeight - 10) {
      y = Math.max(8, e.clientY - r.height - pad);
    }
    atlasTip.style.left = `${x}px`;
    atlasTip.style.top = `${y}px`;
  }
  function hideAtlasTip() {
    _atlasTipOwner = null;
    if (!atlasTip) {
      atlasTip = document.getElementById('atlas-tip');
    }
    if (!atlasTip) {
      return;
    }
    atlasTip.style.display = 'none';
  }

  // Mouseleave never fires when the page scrolls under a still cursor, a pin is re-rendered / removed while
  // Hovered, or a touch "hover" ends  -  so the tip also closes once the pointer is no longer over its owner.
  let _atlasTipOwner = null;
  let _atlasTipGuarded = false;
  function _bindAtlasTipGuards() {
    if (_atlasTipGuarded) {
      return;
    }
    _atlasTipGuarded = true;
    const isOpen = () => atlasTip?.style.display === 'block';
    document.addEventListener(
      'pointermove',
      (e) => {
        if (!isOpen()) {
          return;
        }
        const o = _atlasTipOwner;
        if (!o?.isConnected || !(e.target instanceof Node) || !o.contains(e.target)) {
          hideAtlasTip();
        }
      },
      { passive: true },
    );
    const hide = () => {
      if (isOpen()) {
        hideAtlasTip();
      }
    };
    window.addEventListener('scroll', hide, { passive: true, capture: true });
    document.addEventListener('pointerdown', hide, { passive: true, capture: true });
    window.addEventListener('blur', hide);
    document.addEventListener('visibilitychange', hide);
  }

  function pinTooltipHtml(p) {
    if (!p) {
      return '';
    }
    const lbl = cleanPin(p.l);
    const sub = cleanPin(p.s);
    const codeTag = p.c
      ? `<span class="bg-[#334155] text-amber-400 p-[1px_5px] rounded-[4px] text-[10px] mr-1">${esc(p.c)}</span>`
      : '';
    if (p.k === 'event') {
      return `<div>${codeTag}<b>⚡ ${esc(lbl)}</b></div>${
        sub ? `<div class="mt-[3px] text-slate-200">${esc(sub)}</div>` : ''
      }${
        p.ea
          ? `<div class="mt-[3px] text-[10px] text-amber-400 font-extrabold">Click to jump to Story Beat in Walkthrough&nbsp;→</div>`
          : ''
      }`;
    }
    if (p.k === 'static' || p.k === 'gift') {
      const ic = p.k === 'gift' ? '🎁' : '⭐';
      return `<div>${codeTag}<b>${ic} ${esc(lbl)}</b></div>${
        sub ? `<div class="mt-[3px] text-[#fbcfe8]">${esc(sub)}</div>` : ''
      }<div class="mt-0.5 text-[10px] text-[#f9a8d4] font-extrabold">Click for encounter moveset&nbsp;→</div>`;
    }
    if (p.k === 'trainer') {
      const warning = getTrainers()[String(p.id)]?.tough;
      return (
        (warning ? `<span class="tough-badge">${esc(warning.label)}</span>` : '') +
        `<div>${codeTag}<b>${esc(lbl)}</b> <span class="text-blue-300">(${esc(p.f || 'SINGLE')} · Ace&nbsp;Lv&nbsp;${p.a || '?'})</span></div>` +
        `<div class="mt-[3px] text-slate-200">${esc(p.t || 'Overworld Trainer')}</div>` +
        `<div class="mt-0.5 text-[10px] text-slate-400">Facing ${esc(p.d || '•')} · <span class="text-[#fca5a5] font-bold">Click to view trainer team&nbsp;→</span></div>`
      );
    }
    const _pinItemNm = p.it || (p.its?.length && p.its[0]?.[1]) || '';
    const _itemClickHint = _pinItemNm
      ? '<div class="mt-0.5 text-[10px] text-amber-200 font-bold">Click for item details&nbsp;→</div>'
      : '';
    if (p.k === 'item') {
      return (
        `${codeTag}<b>🔴 Item Pickup:</b> ${esc(lbl)}` +
        (sub ? `<div class="mt-0.5 text-amber-200 text-[10.5px]">${esc(sub)}</div>` : '') +
        _itemClickHint
      );
    }
    if (p.k === 'hidden') {
      return (
        `${codeTag}<b>✦ Hidden Item (Dowsing Machine):</b> ${esc(lbl)}` +
        (sub ? `<div class="mt-0.5 text-sky-200 text-[10.5px]">${esc(sub)}</div>` : '') +
        _itemClickHint
      );
    }
    if (p.k === 'later') {
      const kindTxt = p.ok === 'hidden' ? 'Hidden Item (Dowsing Machine)' : 'Item Pickup';
      return (
        `<div>${codeTag}<b class="text-[#5eead4]">🌊 Return Later (${esc(p.hm || 'HM')}):</b> ${esc(lbl)}</div>` +
        `<div class="mt-[3px] text-slate-300 text-[10.5px]">${kindTxt} · Unlocks ${esc(p.hc || 'later chapter')}</div>${
          _itemClickHint
        }`
      );
    }
    if (p.k === 'postgame') {
      return (
        `<div>${codeTag}<b class="text-[#a5b4fc]">🔒 Return Later (Postgame / Climax):</b> ${esc(lbl)}</div>` +
        `<div class="mt-[3px] text-slate-300 text-[10.5px]">Unlocks ${esc(p.unlock || 'Chapter 10 · Postgame')}</div>${
          _itemClickHint
        }`
      );
    }
    if (p.k === 'grotto') {
      return `${codeTag}<b>🌿 Hidden Grotto Entrance</b><br><span class="text-slate-300">Check Appendix B for Hidden Ability spawns &amp; loot!</span><div class="mt-0.5 text-[10px] text-[#c4b5fd] font-extrabold">Click to jump to Appendix B&nbsp;→</div>`;
    }
    if (p.k === 'interior' || (p.k === 'warp' && p.iz)) {
      const im = MAPS_META !== undefined && p.iz ? MAPS_META[String(p.iz)] : null;
      const ttl = im ? im.t : lbl.replace(/^[→←↑↓➜]\s*/, '');
      return `<div>${codeTag}<b>${esc(lbl)}</b></div>${
        im && im.t && !lbl.includes(im.t) ? `<div class="mt-0.5 text-slate-200">${esc(ttl)}</div>` : ''
      }${
        sub ? `<div class="mt-[3px] text-[#a5f3fc] text-[10.5px]">${esc(sub)}</div>` : ''
      }<div class="mt-0.5 text-[10px] text-[#67e8f9] font-extrabold">${im?.ba ? 'Jump to gym layout' : 'Click to open interior map'}&nbsp;→</div>`;
    }
    const warpLbl = lbl.replace(/^[→←↑↓➜]\s*/, '');
    return `<b>➜ Exit / Warp:</b> ${esc(warpLbl)}${
      p.tl
        ? `<div class="mt-0.5 text-[10.5px] text-emerald-300 font-bold">${warpLbl.includes(p.tl) ? 'Jump to destination' : `Jump to ${esc(warpLabel(p.tl))}`}&nbsp;→</div>`
        : ''
    }`;
  }

  const OLD_NIMBASA_GYM = 585;
  const atlasActiveVar = {};
  function getActiveMapPins(zid) {
    const m = MAPS_META[String(zid)];
    if (!m) {
      return [];
    }
    const vk = atlasActiveVar[String(zid)] || String(zid);
    return m.vp && m.vp[vk] ? m.vp[vk] : m.p || [];
  }

  /** Index of this grotto among grotto pins in the zone (matches Appendix legend order). */
  function grottoOrdinalInZone(pins, idx) {
    let n = -1;
    for (let i = 0; i <= idx; i++) {
      if (pins[i]?.k === 'grotto') {
        n++;
      }
    }
    return Math.max(0, n);
  }

  function atlasPinItemKey(p) {
    const itNm = p?.it || (p?.its?.length && p.its[0]?.[1]) || '';
    if (!itNm) {
      return '';
    }
    return String(itNm)
      .normalize('NFD')
      .replaceAll(/[\u0300-\u036F]/g, '')
      .toLowerCase()
      .replaceAll(/[^a-z0-9]/g, '');
  }

  /** True when a map pin should navigate like its legend row. */
  function atlasPinIsClickable(zid, idx, pin = getActiveMapPins(zid)[idx]) {
    if (!pin) {
      return false;
    }
    if (giftTargets[`${zid}:${idx}`] || pin.ea) {
      return true;
    }
    if ((pin.k === 'interior' || pin.k === 'warp') && pin.iz) {
      return true;
    }
    if (pin.k === 'trainer' && pin.id) {
      return true;
    }
    if (pin.k === 'event' && (pin.ea || /battle:/i.test(cleanPin(pin.l || '')))) {
      return true;
    }
    if (pin.k === 'static' || pin.k === 'gift' || pin.k === 'trade' || pin.k === 'grotto') {
      return true;
    }
    if ((pin.k === 'item' || pin.k === 'hidden' || pin.k === 'later' || pin.k === 'postgame') && atlasPinItemKey(pin)) {
      return true;
    }
    if (pin.k === 'warp' && (pin.th || pin.tz || MAPS_META[String(zid)]?.int)) {
      return true;
    }
    return false;
  }

  /**
   * Shared legend ↔ map-marker navigation. Call from pin onclick and keep
   * destinations identical to Atlas Key rows (gifts, grottos, events, items…).
   */
  function jumpToAtlasPin(zid, idx) {
    const pins = getActiveMapPins(zid);
    const pi = Number(idx);
    const p = pins[pi];
    if (!p) {
      return;
    }
    hideAtlasTip();
    const gift =
      giftTargets[`${zid}:${pi}`] ||
      (p.ea && (p.k === 'static' || p.k === 'gift' || p.k === 'trade') ? String(p.ea) : '');
    if (gift) {
      closeAtlasZoom({ animate: false });
      jumpToGuideAnchor(gift);
      return;
    }
    if (p.ea && p.k === 'event') {
      scrollToMapTarget(String(p.ea));
      return;
    }
    if ((p.k === 'interior' || p.k === 'warp') && p.iz) {
      openInteriorMap(Number(p.iz));
      return;
    }
    if (p.k === 'trainer' && p.id) {
      scrollToMapTrainer(zid, p.id);
      return;
    }
    if (p.k === 'event' && p.ea) {
      scrollToMapTarget(String(p.ea));
      return;
    }
    if (p.k === 'event' && /battle:/i.test(cleanPin(p.l || ''))) {
      scrollToMapBattleEvent(zid, pi);
      return;
    }
    if (p.k === 'static' || p.k === 'gift') {
      openStaticFromAtlasPin(zid, pi);
      return;
    }
    if (p.k === 'trade' && p.ea) {
      scrollToMapTarget(String(p.ea));
      return;
    }
    if (p.k === 'item' || p.k === 'hidden' || p.k === 'later' || p.k === 'postgame') {
      const ik = atlasPinItemKey(p);
      if (ik) {
        openItemModal(ik);
      }
      return;
    }
    if (p.k === 'grotto') {
      const anchor = resolveGrottoAnchor(cleanPin(p.l || p.c || ''), `zone-${zid}`, grottoOrdinalInZone(pins, pi));
      closeAtlasZoom({ animate: false });
      scrollToMapTarget(anchor);
      return;
    }
    if (p.k === 'warp' && (p.th || p.tz)) {
      scrollToMapTarget(String(p.th || `zone-${p.tz}`));
      return;
    }
    if (p.k === 'warp' && MAPS_META[String(zid)]?.int) {
      exitInteriorMap(zid);
    }
  }

  function warpArrow(x, y, label) {
    return `<span aria-hidden="true" class="pointer-events-none icon-[lucide--arrow-right] size-[18px]" style="rotate:${warpAngle(x, y, label)}deg"></span>`;
  }

  function buildAtlasPinsLayerHtml(zid, pinsList) {
    const leaders = [];
    const pinsHtml = (pinsList || [])
      .map((p, idx) => {
        const warning = p.k === 'trainer' && getTrainers()[String(p.id)]?.tough;
        let cls = 'atlas-pin ';
        let inner = '';
        const lbl = cleanPin(p.l);
        const tag = p.k !== 'warp' && p.k !== 'trainer' ? `<span class="ap-tag">${esc(lbl)}</span>` : '';
        if (p.k === 'event') {
          cls += 'ap-event';
          inner = esc(p.c || 'E') + tag;
        } else if (p.k === 'static' || p.k === 'gift' || p.k === 'trade') {
          cls += 'ap-special';
          inner = esc(p.c || (p.k === 'trade' ? '🤝' : '★')) + tag;
        } else if (p.k === 'trainer') {
          cls += warning ? 'ap-trainer tough-pin' : 'ap-trainer';
          inner = esc(p.c || p.d || 'T');
        } else if (p.k === 'item') {
          cls += 'ap-item';
          inner = esc(p.c || '●') + tag;
        } else if (p.k === 'hidden') {
          cls += 'ap-hidden';
          inner = esc(p.c || 'H') + tag;
        } else if (p.k === 'later') {
          cls += 'ap-later';
          inner = esc(p.c || '🌊') + tag;
        } else if (p.k === 'postgame') {
          cls += 'ap-postgame';
          inner = esc(p.c || '🔒') + tag;
        } else if (p.k === 'grotto') {
          cls += 'ap-grotto';
          inner = esc(p.c || 'G');
        } else if (p.k === 'interior') {
          cls += 'ap-interior';
          inner = esc(p.c || 'B') + tag;
        } else {
          cls += 'ap-warp';
          inner = warpArrow(p.ax ?? p.x, p.ay ?? p.y, p.l);
        }
        let clickAttr = '';
        const ik = atlasPinItemKey(p);
        if (atlasPinIsClickable(zid, idx, p)) {
          clickAttr =
            (ik && (p.k === 'item' || p.k === 'hidden' || p.k === 'later' || p.k === 'postgame')
              ? ` data-item-link="${esc(ik)}"`
              : '') + ` onclick="event.stopPropagation();jumpToAtlasPin(${zid},${idx})"`;
        }
        const _pinTrkK = p.k === 'trainer' && p.id > 0 ? trkKeyForTid(p.id) : `mp:${zid}:${idx}`;
        const colCls = TRK !== undefined && TRK[_pinTrkK] ? ' collected' : '';
        let pxS = Number(p.x);
        let pyS = Number(p.y);
        if (p.k === 'warp') {
          pxS = Math.round(Math.max(2, Math.min(98, pxS)) * 100) / 100;
          pyS = Math.round(Math.max(3, Math.min(97, pyS)) * 100) / 100;
        } else {
          pxS = Math.round(Math.max(3, Math.min(97, pxS)) * 100) / 100;
          pyS = Math.round(Math.max(3.5, Math.min(96.5, pyS)) * 100) / 100;
        }
        const ax = p.ax === undefined ? pxS : Number(p.ax);
        const ay = p.ay === undefined ? pyS : Number(p.ay);
        const showLd = p.ld === undefined ? Math.hypot(pxS - ax, pyS - ay) >= 1.1 : !!p.ld;
        const lk = p.k === 'static' || p.k === 'gift' ? 'special' : p.k === 'postgame' ? 'later' : p.k;
        let dotHtml = '';
        if (showLd) {
          leaders.push(
            `<g class="al-seg al-${lk}" data-pi="${idx}"><line class="al-bg" x1="${ax}" y1="${ay}" x2="${pxS}" y2="${pyS}" vector-effect="non-scaling-stroke"/><line class="al-fg" x1="${ax}" y1="${ay}" x2="${pxS}" y2="${pyS}" vector-effect="non-scaling-stroke"/></g>`,
          );
          dotHtml = `<span class="al-dot-pin al-${lk}" data-pi="${idx}" style="left:${ax}%;top:${ay}%"></span>`;
        }
        return (
          `${
            dotHtml
          }<div class="${cls}${colCls}" ${clickAttr ? `role="button" tabindex="0" data-keyboard-action` : ''} ${clickAttr || p.k === 'warp' ? `aria-label="${esc(p.l || p.c || 'Map marker')}${warning ? ' · ' + esc(warning.label) : ''}"` : ''} data-pi="${idx}" data-ax="${ax}" data-ay="${ay}" data-lk="${lk}" style="left:${pxS}%;top:${pyS}%" ` +
          `onmouseenter="showAtlasTip(event, pinTooltipHtml(getActiveMapPins('${zid}')[${idx}]))" ` +
          `onmousemove="moveAtlasTip(event)" onmouseleave="hideAtlasTip()"${clickAttr}>${inner}</div>`
        );
      })
      .join('');
    const leaderSvg =
      leaders.length > 0
        ? `<svg class="atlas-leaders" viewBox="0 0 100 100" preserveAspectRatio="none">${leaders.join('')}</svg>`
        : '';
    return leaderSvg + pinsHtml;
  }
  // Map panes can change size independently of the window while images decode
  // or a modal switches between a building and an outdoor map.
  const atlasSizes = new WeakMap();
  const atlasObserver = new ResizeObserver((entries) => {
    for (const { target } of entries) {
      const size = atlasSizes.get(target);
      if (size?.width !== target.clientWidth || size?.height !== target.clientHeight) {
        layoutAtlasViewport(target);
      }
    }
  });
  function layoutAtlasViewport(vp) {
    if (!vp) {
      return;
    }
    const W = vp.clientWidth;
    const H = vp.clientHeight;
    if (!atlasSizes.has(vp)) atlasObserver.observe(vp);
    atlasSizes.set(vp, { width: W, height: H });
    if (W < 40 || H < 40) return;
    const pins = [...vp.querySelectorAll('.atlas-pin')].filter((el) => el.offsetWidth && el.offsetHeight);
    const markers = pins.map((el) => ({
      x: (Number.parseFloat(el.dataset.ax || el.style.left) * W) / 100,
      y: (Number.parseFloat(el.dataset.ay || el.style.top) * H) / 100,
      width: el.offsetWidth,
      height: el.offsetHeight,
      warp: el.classList.contains('ap-warp'),
    }));
    const controls = [...vp.querySelectorAll('.atlas-layer-btn')]
      .filter((el) => el.offsetWidth)
      .map((el) => ({
        x: el.offsetLeft + el.offsetWidth / 2,
        y: el.offsetTop + el.offsetHeight / 2,
        width: el.offsetWidth,
        height: el.offsetHeight,
      }));
    const positions = placeMarkers(markers, W, H, controls);
    const NS = 'http://www.w3.org/2000/svg';
    let svg = vp.querySelector('svg.atlas-leaders');
    for (const [i, el] of pins.entries()) {
      const { pi } = el.dataset;
      const lk = el.dataset.lk || 'item';
      const anchor = markers[i];
      const { x, y, width, height } = positions[i];
      const nx = +((x / W) * 100).toFixed(4);
      const ny = +((y / H) * 100).toFixed(4);
      const axp = (anchor.x / W) * 100;
      const ayp = (anchor.y / H) * 100;
      el.style.left = `${nx}%`;
      el.style.top = `${ny}%`;
      const dx = anchor.x - x;
      const dy = anchor.y - y;
      const needsLine = Math.abs(dx) > width / 2 || Math.abs(dy) > height / 2;
      // Collision offsets affect only the connector. The arrow describes travel.
      let seg = svg ? svg.querySelector(`g.al-seg[data-pi="${pi}"]`) : null;
      let dot = vp.querySelector(`.al-dot-pin[data-pi="${pi}"]`);
      if (needsLine) {
        if (!svg) {
          svg = document.createElementNS(NS, 'svg');
          svg.setAttribute('class', 'atlas-leaders');
          svg.setAttribute('viewBox', '0 0 100 100');
          svg.setAttribute('preserveAspectRatio', 'none');
          const imgEl = vp.querySelector('img.atlas-img');
          if (imgEl?.nextSibling) {
            vp.insertBefore(svg, imgEl.nextSibling);
          } else {
            vp.append(svg);
          }
        }
        if (!seg) {
          seg = document.createElementNS(NS, 'g');
          seg.setAttribute('class', `al-seg al-${lk}`);
          seg.dataset.pi = pi;
          const l1 = document.createElementNS(NS, 'line');
          l1.setAttribute('class', 'al-bg');
          l1.setAttribute('vector-effect', 'non-scaling-stroke');
          const l2 = document.createElementNS(NS, 'line');
          l2.setAttribute('class', 'al-fg');
          l2.setAttribute('vector-effect', 'non-scaling-stroke');
          seg.append(l1);
          seg.append(l2);
          svg.append(seg);
        }
        seg.querySelectorAll('line').forEach((ln) => {
          ln.setAttribute('x1', axp);
          ln.setAttribute('y1', ayp);
          ln.setAttribute('x2', nx);
          ln.setAttribute('y2', ny);
        });
        if (!dot) {
          dot = document.createElement('span');
          dot.className = `al-dot-pin al-${lk}`;
          dot.dataset.pi = pi;
          vp.insertBefore(dot, el);
        }
        if (el.classList.contains('grotto-target')) {
          seg.classList.add('grotto-target');
          dot.classList.add('grotto-target');
        }
        dot.style.left = `${axp}%`;
        dot.style.top = `${ayp}%`;
      } else {
        if (seg) {
          seg.remove();
        }
        if (dot) {
          dot.remove();
        }
      }
    }
  }
  function _refreshViewportPins(vp, zid) {
    if (!vp) {
      return;
    }
    vp.querySelectorAll('.atlas-pin, .atlas-leaders, .al-dot-pin').forEach((el) => el.remove());
    vp.insertAdjacentHTML('beforeend', replaceUiEmojis(buildAtlasPinsLayerHtml(zid, getActiveMapPins(zid))));
    requestAnimationFrame(() => {
      layoutAtlasViewport(vp);
    });
  }
  function setAtlasVariant(zid, vKey, btn) {
    if (!coreReady) {
      ensureCoreLoaded().then(() => {
        setAtlasVariant(zid, vKey, btn);
      });
      return;
    }
    const uri = getMapImg(vKey);
    if (!uri) {
      return;
    }
    atlasActiveVar[String(zid)] = String(vKey);
    const m = MAPS_META[String(zid)];
    const hasVarPins = Boolean(m && m.vp);
    const card = document.getElementById(`zone-${zid}`);
    if (card) {
      const vp = card.querySelector('.atlas-viewport');
      const img = vp && vp.querySelector('img.atlas-img');
      if (img) {
        img.src = uri;
      }
      card
        .querySelectorAll('.atlas-var-btn')
        .forEach((b) => b.classList.toggle('active', b.dataset.vk === String(vKey)));
      card.querySelectorAll('.ak-var-pane').forEach((p) => p.classList.toggle('active', p.dataset.vk === String(vKey)));
      if (hasVarPins) {
        _refreshViewportPins(vp, zid);
      }
    }
    const mb = document.querySelector('#atlas-modal-body');
    if (mb && mb.dataset.zid === String(zid)) {
      const mvp = mb.querySelector('.atlas-viewport');
      const mimg = mvp && mvp.querySelector('img.atlas-img');
      if (mimg) {
        mimg.src = uri;
      }
      const amVars = document.querySelector('#atlas-modal-vars');
      if (amVars) {
        amVars
          .querySelectorAll('.atlas-var-btn')
          .forEach((b) => b.classList.toggle('active', b.dataset.vk === String(vKey)));
      }
      if (btn?.closest?.('.atlas-modal-vars') && typeof btn.scrollIntoView === 'function') {
        btn.scrollIntoView({ behavior: scrollBehavior(), block: 'nearest', inline: 'nearest' });
      }
      if (hasVarPins) {
        _refreshViewportPins(mvp, zid);
      }
    }
  }

  function buildAtlasModalVarsHtml(zid) {
    const m = MAPS_META[String(zid)];
    if (!m?.v || m.v.length <= 1) {
      return '';
    }
    const activeKey = atlasActiveVar[String(zid)] || String(zid);
    return `<span class="atlas-var-lbl"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-map"/></svg><span><span class="amv-lbl-long">Map </span>Variant:</span></span>${m.v
      .map(
        (v) =>
          `<button type="button" class="atlas-var-btn${v.k === activeKey ? ' active' : ''}" data-vk="${esc(v.k)}" onclick="setAtlasVariant(${zid},'${esc(v.k)}',this)">${esc(v.l)}</button>`,
      )
      .join('')}`;
  }

  function buildAtlasViewportHtml(zid, inline = false) {
    const m = MAPS_META[String(zid)];
    if (!m) {
      return '';
    }
    const activeKey = atlasActiveVar[String(zid)] || String(zid);
    const src = getMapImg(activeKey) || getMapImg(m.ik || zid) || '';
    const pinsLayer = buildAtlasPinsLayerHtml(zid, getActiveMapPins(zid));
    const size = inline ? ` style="--mw:${m.w}px;--mar:${m.w / m.h}"` : '';
    return (
      `<div class="atlas-viewport"${size}>` +
      `<img class="atlas-img" ${inline ? `data-map="${zid}"` : 'fetchpriority="high"'} style="aspect-ratio:${m.w}/${m.h}" src="${src}" alt="${esc(m.t)}" width="${m.w}" height="${m.h}">${pinsLayer}</div>`
    );
  }

  // ── Map layer settings (one site-wide preference, opened from the sliders button on each map) ──
  const MAP_LAYER_KEY = 'bb2-map-layers';
  const MAP_LAYERS = [
    ['event', '⚡ Events'],
    ['special', '★ Static'],
    ['item', '● Items'],
    ['hidden', '✦ Hidden'],
    ['later', '🌊 Later HM'],
    ['trainer', '⚔ Trainers'],
    ['grotto', '🌿 Grottos'],
    ['interior', '🏠 Buildings'],
    ['warp', '➜ Exits'],
  ];
  function _readMapLayers() {
    try {
      const v = JSON.parse(localStorage.getItem(MAP_LAYER_KEY) || '{}');
      return { hidden: Array.isArray(v.hidden) ? v.hidden : [], labels: Boolean(v.labels) };
    } catch {
      return { hidden: [], labels: false };
    }
  }
  function _applyMapLayers(st) {
    const root = document.documentElement;
    for (const [k] of MAP_LAYERS) {
      root.classList.toggle('map-hide-' + k, st.hidden.includes(k));
    }
    root.classList.toggle('map-show-labels', st.labels);
    appState.atlasLabels = st.labels;
  }
  function setMapLayer(kind, on) {
    const st = _readMapLayers();
    if (kind === 'labels') {
      st.labels = !!on;
    } else {
      st.hidden = on ? st.hidden.filter((k) => k !== kind) : [...new Set([...st.hidden, kind])];
    }
    try {
      localStorage.setItem(MAP_LAYER_KEY, JSON.stringify(st));
    } catch {}
    _applyMapLayers(st);
    if (kind !== 'labels') document.querySelectorAll('.atlas-viewport').forEach(layoutAtlasViewport);
  }
  function _mapLayerMenuHtml() {
    const st = _readMapLayers();
    const row = (k, lbl, on) =>
      `<label class="mlp-row mlp-${k}"><input type="checkbox"${on ? ' checked' : ''} onchange="setMapLayer('${k}',this.checked)"><span>${lbl}</span></label>`;
    return (
      `<div class="mlp-hdr [margin:0_2px_7px] text-[10px] font-black tracking-[0.07em] uppercase text-slate-600">Show on maps</div>` +
      `<div class="mlp-grid">${MAP_LAYERS.map(([k, lbl]) => row(k, lbl, !st.hidden.includes(k))).join('')}</div>` +
      `<div class="mlp-sep h-px my-1.5 mx-0.5 bg-slate-200"></div>${row('labels', '🏷 Callouts', st.labels)}`
    );
  }
  function closeMapLayerMenu() {
    const pop = document.querySelector('#map-layer-pop');
    if (pop) {
      pop.hidden = true;
    }
    document.querySelectorAll('.atlas-layer-btn.is-on').forEach((b) => {
      b.classList.remove('is-on');
      b.setAttribute('aria-expanded', 'false');
    });
  }
  let layerMenuScrollY = 0;
  function openMapLayerMenu(btn) {
    let pop = document.querySelector('#map-layer-pop');
    if (pop && !pop.hidden && btn.classList.contains('is-on')) {
      closeMapLayerMenu();
      return;
    }
    closeMapLayerMenu();
    if (!pop) {
      pop = document.createElement('div');
      pop.id = 'map-layer-pop';
      pop.className = 'map-layer-pop';
      pop.setAttribute('role', 'dialog');
      pop.setAttribute('aria-label', 'Map layers');
      document.body.append(pop);
      document.addEventListener('click', (e) => {
        const p = document.querySelector('#map-layer-pop');
        if (p && !p.hidden && !e.target.closest('#map-layer-pop, .atlas-layer-btn')) {
          closeMapLayerMenu();
        }
      });
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          closeMapLayerMenu();
        }
      });
      window.addEventListener('resize', closeMapLayerMenu, { passive: true });
      window.addEventListener(
        'scroll',
        (e) => {
          // A queued document scroll can arrive after the opening click.
          if (pop.hidden || (e.target === document && window.scrollY === layerMenuScrollY)) return;
          if (!(e.target instanceof Element && e.target.closest('#map-layer-pop'))) {
            closeMapLayerMenu();
          }
        },
        { passive: true, capture: true },
      );
    }
    layerMenuScrollY = window.scrollY;
    pop.innerHTML = replaceUiEmojis(_mapLayerMenuHtml());
    pop.hidden = false;
    btn.classList.add('is-on');
    btn.setAttribute('aria-expanded', 'true');
    // Right-aligned under the button (flips above when there's no room), kept 8px inside the viewport
    const r = btn.getBoundingClientRect();
    const pw = pop.offsetWidth;
    const ph = pop.offsetHeight;
    const vw = document.documentElement.clientWidth;
    const vh = window.innerHeight;
    const left = Math.max(8, Math.min(vw - pw - 8, r.right - pw));
    const top = r.bottom + 6 + ph <= vh - 8 ? r.bottom + 6 : Math.max(8, r.top - ph - 6);
    pop.style.left = `${Math.round(left)}px`;
    pop.style.top = `${Math.round(top)}px`;
  }
  const _MAP_LAYER_BTN =
    '<button type="button" class="atlas-layer-btn" aria-label="Map layers" aria-haspopup="dialog" aria-expanded="false" title="Map layers" onclick="event.stopPropagation();openMapLayerMenu(this)"><svg class="ui-ic" aria-hidden="true"><use href="#ic-sliders"/></svg></button>';
  /** @param {Readonly<Pick<ParentNode,'querySelectorAll'>>} root - Generated map content. */
  const upgradeMapActions = (root) => {
    for (const action of root.querySelectorAll('.ak-row[onclick], .gp-choice-opt[onclick]')) {
      if (action instanceof HTMLElement && !action.querySelector('a, button, input')) {
        enableKeyboardAction(action);
      }
    }
    root.querySelectorAll('.ak-row[onmouseenter^="hiZonePin"]:not([data-guide-jump])').forEach((row) => {
      const target = giftRowTarget(row.getAttribute('onmouseenter'));
      const title = row.querySelector('b');
      if (!target || !title || title.closest('a') || !(row instanceof HTMLElement)) {
        return;
      }
      row.dataset.guideJump = target;
      row.classList.add('ak-jump');
      const link = document.createElement('a');
      link.className = 'ak-link';
      link.href = `#${target}`;
      title.replaceWith(link);
      link.append(title);
    });
    // Connection / warp <a href="#zone-…"> must use scrollToMapTarget (sticky offset +
    // close World Map). Native hash jumps ignore the header and look like a miss.
    root.querySelectorAll('a.ak-link[href^="#"]').forEach((link) => {
      if (!(link instanceof HTMLAnchorElement) || link.dataset.warpBound) {
        return;
      }
      link.dataset.warpBound = '1';
      link.addEventListener('click', (e) => {
        const id = (link.getAttribute('href') || '').replace(/^#/, '');
        if (!id) {
          return;
        }
        e.preventDefault();
        e.stopPropagation();
        if (typeof window.scrollToMapTarget === 'function') {
          window.scrollToMapTarget(id);
        } else if (typeof window.scrollToAnchor === 'function') {
          window.scrollToAnchor(id);
        }
      });
    });
  };

  /** Build-time atlas markup: drop the inline layer pills + jump bar; give each map its layers button */
  function _upgradeAtlasChrome(root) {
    if (!root?.querySelectorAll) {
      return;
    }
    upgradeEncounterMoves(root);
    upgradeStaticRoutes(root, renderStaticCard).catch(() => {
      /* Atlas key wiring is best-effort; map pins still jump via jumpToAtlasPin. */
    });
    // Older guide packs describe a direct climb and miss the return to 1F.
    const directions = root.querySelector('#zone-32 .cp-gym .cp-steps');
    if (directions && !directions.querySelector('a[href="#zone-29"]')) {
      directions.innerHTML =
        '<li>Ride the middle cocoon to 2F, then take the right one to 3F.</li><li>Jack’s cocoon drops you back to 1F. Enter Gary’s cocoon from the right, then the west cocoon from the left.</li><li><a href="#zone-29" class="ak-link">Follow the five rides to Burgh →</a></li>';
    }
    upgradeMapActions(root);
    root.querySelectorAll('.atlas-filters, .atlas-jumpbar').forEach((el) => el.remove());
    root.querySelectorAll('.atlas-viewport').forEach((vp) => {
      if (vp.closest('#atlas-modal') || vp.querySelector(':scope > .atlas-layer-btn')) {
        return;
      }
      const zid = vp.querySelector('img[data-map]')?.dataset.map;
      const pins = getActiveMapPins(zid);
      if (Number(zid) === OLD_NIMBASA_GYM) {
        vp.removeAttribute('onclick');
        vp.removeAttribute('title');
      }
      if (!vp.hasAttribute('onclick')) vp.classList.add('cursor-default!');
      if (vp.hasAttribute('onclick')) {
        vp.insertAdjacentHTML(
          'afterbegin',
          '<button type="button" class="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-background focus:text-foreground focus:p-2">Zoom map</button>',
        );
      }
      vp.querySelectorAll('.atlas-pin[data-pi]').forEach((pin) => {
        if (!(pin instanceof HTMLElement)) {
          return;
        }
        const pi = Number(pin.dataset.pi);
        const info = pins[pi];
        if (pin.classList.contains('ap-warp')) {
          const full = info?.l || pin.getAttribute('aria-label') || pin.textContent;
          pin.setAttribute('aria-label', full);
          pin.innerHTML = warpArrow(
            Number(pin.dataset.ax ?? info?.ax ?? info?.x),
            Number(pin.dataset.ay ?? info?.ay ?? info?.y),
            full,
          );
        }
        if (!atlasPinIsClickable(zid, pi, info)) {
          return;
        }
        const ik = atlasPinItemKey(info);
        if (ik && (info.k === 'item' || info.k === 'hidden' || info.k === 'later' || info.k === 'postgame')) {
          pin.setAttribute('data-item-link', ik);
        }
        // Same destination path as Atlas Key legend rows (including Hidden Grottos).
        pin.setAttribute('onclick', `event.stopPropagation();jumpToAtlasPin(${Number(zid)},${pi})`);
        pin.setAttribute('role', 'button');
        pin.setAttribute('tabindex', '0');
        pin.setAttribute('data-keyboard-action', '');
        pin.setAttribute('aria-label', info?.l || pin.textContent || 'Map marker');
        enableKeyboardAction(pin);
      });
      vp.insertAdjacentHTML('beforeend', _MAP_LAYER_BTN);
      atlasObserver.observe(vp);
    });
  }
  _applyMapLayers(_readMapLayers());
  if (document.readyState === 'loading') {
    document.addEventListener(
      'DOMContentLoaded',
      () => {
        _upgradeAtlasChrome(document);
      },
      { once: true },
    );
  } else {
    _upgradeAtlasChrome(document);
  }

  function toggleAtlasLabels(chId, on) {
    const box = document.getElementById(`atlas-${chId}`);
    if (box) {
      box.classList.toggle('show-labels', on);
    }
  }

  function toggleAtlasLayer(chId, kind, on) {
    const box = document.getElementById(`atlas-${chId}`);
    if (box) {
      box.classList.toggle('hide-' + kind, !on);
    }
  }

  function hiZonePin(zid, idx, on) {
    for (const id of [`zone-${zid}`, `bt-z${zid}`]) {
      const card = document.querySelector(`#${id}`);
      if (card) {
        card.querySelectorAll(`[data-pi="${idx}"]`).forEach((el) => el.classList.toggle('hi', on));
      }
    }
  }

  function toggleCasteliaZoom(button) {
    const canvas = button.nextElementSibling;
    const magnified = button.getAttribute('aria-pressed') !== 'true';
    button.setAttribute('aria-pressed', String(magnified));
    canvas.scrollLeft = (canvas.scrollWidth - canvas.clientWidth) / 2;
    canvas.scrollTop = (canvas.scrollHeight - canvas.clientHeight) / 2;
  }

  function hiCastelia(cid, on) {
    document.querySelectorAll(`.cm-node[data-cid="${cid}"]`).forEach((el) => el.classList.toggle('hi', on));
  }

  function isModalOpen(el) {
    return Boolean(el?.classList?.contains('is-open'));
  }
  ['atlas-modal', 'guide-modal'].forEach((id) => {
    const dlg = document.querySelector(`#${id}`);
    if (!dlg) {
      return;
    }
    let lastTouchX = 0;
    let lastTouchY = 0;
    dlg.addEventListener(
      'touchstart',
      (e) => {
        if (!isModalOpen(dlg) || e.touches?.length !== 1) {
          return;
        }
        lastTouchX = e.touches[0].clientX;
        lastTouchY = e.touches[0].clientY;
      },
      { passive: true },
    );
    const guardBgScroll = (e) => {
      if (!isModalOpen(dlg)) {
        return;
      }
      const isTouch = e.type === 'touchmove';
      if (isTouch && e.touches?.length !== 1) {
        return;
      }
      let delta = null;
      if (isTouch) {
        const t = e.touches[0];
        delta = { dx: t.clientX - lastTouchX, dy: t.clientY - lastTouchY };
        lastTouchX = t.clientX;
        lastTouchY = t.clientY;
      }
      if (!canModalScrollInDirection(e.target, dlg, delta) && e.cancelable) {
        e.preventDefault();
      }
    };
    dlg.addEventListener('wheel', guardBgScroll, { passive: false });
    dlg.addEventListener('touchmove', guardBgScroll, { passive: false });
  });
  let _azBaseW = 900;
  let _azScale = 1;
  const _azFitScale = 1;

  function _syncAtlasZoomBtns() {
    const fitBtn = document.querySelector('#az-fit-btn');
    const b150 = document.querySelector('#az-150-btn');
    const b200 = document.querySelector('#az-200-btn');
    if (fitBtn) {
      fitBtn.classList.toggle('active', Math.abs(_azScale - _azFitScale) < 0.04);
    }
    if (b150) {
      b150.classList.toggle('active', Math.abs(_azScale - 1.5) < 0.04);
    }
    if (b200) {
      b200.classList.toggle('active', Math.abs(_azScale - 2.0) < 0.04);
    }
  }

  function _applyAtlasZoom(scale, pointer) {
    const mb = document.querySelector('#atlas-modal-body');
    if (!mb) {
      return;
    }
    const vp = mb.querySelector('.atlas-viewport');
    if (!vp) {
      return;
    }
    // The map can be centered on one axis and scrollable on the other.
    // Measure its actual position so padding and auto margins never become pan.
    const pane = mb.getBoundingClientRect();
    const before = vp.getBoundingClientRect();
    const x = pointer?.clientX ?? pane.left + mb.clientWidth / 2;
    const y = pointer?.clientY ?? pane.top + mb.clientHeight / 2;
    const rx = Math.max(0, Math.min(1, (x - before.left) / (before.width || 1)));
    const ry = Math.max(0, Math.min(1, (y - before.top) / (before.height || 1)));
    _azScale = Math.max(0.5, Math.min(3.5, scale));
    const targetW = Math.round(_azBaseW * _azScale);
    vp.style.width = `${targetW}px`;
    const pctEl = document.querySelector('#az-pct');
    if (pctEl) {
      pctEl.textContent = Math.round(_azScale * 100) + '%';
    }
    _syncAtlasZoomBtns();
    layoutAtlasViewport(vp);
    // Commit the scroll position with the resize, before the next wheel event.
    const after = vp.getBoundingClientRect();
    mb.scrollLeft += after.left + rx * after.width - x;
    mb.scrollTop += after.top + ry * after.height - y;
  }

  function stepAtlasZoom(delta) {
    _applyAtlasZoom(_azScale + delta);
  }
  function setAtlasZoomPct(s) {
    _applyAtlasZoom(s);
  }
  function fitAtlasZoom() {
    const body = document.querySelector('#atlas-modal-body');
    const viewport = body?.querySelector('.atlas-viewport');
    const map = MAPS_META[body?.dataset.zid];
    if (!viewport || !map?.w || !map.h) {
      return;
    }
    // Measure the pane after the toolbar and any interior legend have taken their space.
    const style = getComputedStyle(body);
    const width = body.clientWidth - Number.parseFloat(style.paddingLeft) - Number.parseFloat(style.paddingRight);
    const height = body.clientHeight - Number.parseFloat(style.paddingTop) - Number.parseFloat(style.paddingBottom);
    const borderX = viewport.offsetWidth - viewport.clientWidth;
    const borderY = viewport.offsetHeight - viewport.clientHeight;
    _azBaseW = Math.max(1, Math.floor(Math.min(width, ((height - borderY) * map.w) / map.h + borderX)));
    _applyAtlasZoom(_azFitScale);
  }
  function toggleModalAtlasLabels() {
    setMapLayer('labels', !_readMapLayers().labels);
  }

  function openAtlasZoomByZid(zid, chId, grottoId) {
    if (!coreReady) {
      ensureCoreLoaded().then(() => {
        openAtlasZoomByZid(zid, chId, grottoId);
      });
      return;
    }
    const box = document.getElementById(`atlas-${chId}`);
    const m = MAPS_META[String(zid)];
    if (!m) {
      return;
    }
    if (navigateToGymLayout(zid, m)) return;
    _setAtlasInteriorMode(false);
    document.querySelector('#atlas-modal-ttl').textContent = m.t || 'Map Zoom';
    const amSub = document.querySelector('#atlas-modal-sub');
    if (amSub) {
      amSub.textContent = m.s || '';
    }
    const amVars = document.querySelector('#atlas-modal-vars');
    if (amVars) {
      const varsHtml = buildAtlasModalVarsHtml(zid);
      amVars.innerHTML = replaceUiEmojis(varsHtml);
      amVars.hidden = !varsHtml;
      amVars.scrollLeft = 0;
    }
    const mb = document.querySelector('#atlas-modal-body');
    mb.dataset.zid = String(zid);
    mb.innerHTML = `<div class="atlas-stage-shell">${buildAtlasViewportHtml(zid)}</div>`;
    const entrance = grottoId == null ? null : grottoMapTarget(grottoId);
    const pin = entrance?.zid === Number(zid) ? mb.querySelectorAll('.ap-grotto')[entrance.ordinal] : null;
    if (pin) {
      pin.classList.add('grotto-target');
      pin.setAttribute('aria-label', `${pin.getAttribute('aria-label')} #${grottoId}`);
      if (amSub) amSub.textContent = `${pin.getAttribute('aria-label')} · ${pin.textContent}`;
    }
    const modal = document.querySelector('#atlas-modal');
    const atlasWasOpen = modal.classList.contains('is-open') || (modal instanceof HTMLDialogElement && modal.open);
    modal.className = 'atlas-modal is-open';
    if (modal instanceof HTMLDialogElement && !modal.open) {
      modal.showModal();
    }
    if (!atlasWasOpen) {
      lockBodyScroll();
    }
    if (box) {
      ['event', 'special', 'trainer', 'item', 'hidden', 'later', 'grotto', 'warp'].forEach((k) => {
        if (box.classList.contains(`hide-${k}`)) {
          modal.classList.add('hide-' + k);
        }
      });
      if (box.classList.contains('show-labels')) {
        modal.classList.add('show-labels');
      }
    }
    appState.atlasLabels = modal.classList.contains('show-labels') || _readMapLayers().labels;
    mb.scrollTop = 0;
    mb.scrollLeft = 0;
    fitAtlasZoom();
    pin?.focus({ preventScroll: true });
    presentDialog(modal);
  }

  // Interactive drag-to-pan, wheel zoom & keyboard shortcuts inside full-screen map viewer
  (function initAtlasPanZoom() {
    const mb = document.querySelector('#atlas-modal-body');
    const modal = document.querySelector('#atlas-modal');
    if (!mb || !modal) {
      return;
    }
    if ('ResizeObserver' in window) {
      new ResizeObserver(() => {
        if (isModalOpen(modal) && _azScale === _azFitScale) {
          fitAtlasZoom();
        }
      }).observe(mb);
    }
    let dragging = false;
    let sl = 0;
    let st = 0;
    let sx = 0;
    let sy = 0;
    mb.addEventListener('mousedown', (e) => {
      if (e.button !== 0 || e.target.closest('.atlas-pin, button')) {
        return;
      }
      dragging = true;
      sx = e.clientX;
      sy = e.clientY;
      sl = mb.scrollLeft;
      st = mb.scrollTop;
      mb.classList.add('dragging');
    });
    window.addEventListener('mousemove', (e) => {
      if (!dragging) {
        return;
      }
      mb.scrollLeft = sl - (e.clientX - sx);
      mb.scrollTop = st - (e.clientY - sy);
    });
    window.addEventListener('mouseup', () => {
      if (!dragging) {
        return;
      }
      dragging = false;
      mb.classList.remove('dragging');
    });
    mb.addEventListener('dblclick', (e) => {
      if (e.target.closest('.atlas-pin, button')) {
        return;
      }
      _applyAtlasZoom(_azScale >= 1.65 ? _azFitScale : 1.75, e);
    });
    mb.addEventListener(
      'wheel',
      (e) => {
        if (!isModalOpen(modal) || (!e.ctrlKey && !e.metaKey)) {
          return;
        }
        e.preventDefault();
        _applyAtlasZoom(_azScale * (e.deltaY < 0 ? 1.15 : 0.87), e);
      },
      { passive: false },
    );
    document.addEventListener('keydown', (e) => {
      if (!isModalOpen(modal) || !modal.contains(e.target) || e.ctrlKey || e.metaKey || e.altKey) {
        return;
      }
      if (e.key === '+' || e.key === '=') {
        e.preventDefault();
        stepAtlasZoom(0.25);
      } else if (e.key === '-' || e.key === '_') {
        e.preventDefault();
        stepAtlasZoom(-0.25);
      } else if (e.key === '0') {
        e.preventDefault();
        fitAtlasZoom();
      }
    });
  })();

  function closeAtlasZoom(opts = {}) {
    const modal = document.querySelector('#atlas-modal');
    const atlasWasOpen = Boolean(
      modal?.classList?.contains('is-open') || (modal instanceof HTMLDialogElement && modal.open),
    );
    const finishClose = () => {
      // Hide CSS shell before leaving the top layer  -  Esc can clear [open]/::backdrop
      // while .is-open alone keeps the modal painted.
      if (modal) {
        modal.classList.remove('is-open');
      }
      if (modal instanceof HTMLDialogElement) {
        modal.close();
      }
      if (atlasWasOpen) {
        unlockBodyScroll();
      }
      const amVars = document.querySelector('#atlas-modal-vars');
      if (amVars) {
        amVars.innerHTML = '';
        amVars.hidden = true;
        amVars.scrollLeft = 0;
      }
      const mb = document.querySelector('#atlas-modal-body');
      if (mb) {
        mb.scrollTop = 0;
        mb.scrollLeft = 0;
        mb.innerHTML = '';
      }
      _setAtlasInteriorMode(false);
      hideAtlasTip();
      if (atlasTip.parentNode !== document.body) {
        document.body.append(atlasTip);
      }
    };
    if (modal) dismissDialog(modal, finishClose, !atlasWasOpen || opts.animate === false);
  }

  // ---------------------------------------------------------------------------
  // Building interiors and inline gym layouts share pins, floors and legends.
  // ---------------------------------------------------------------------------
  const _AK_COLORS = {
    event: ['#f59e0b', '#0f172a'],
    special: ['#db2777', '#fff'],
    item: ['#fef08a', '#0f172a'],
    hidden: ['#0284c7', '#fff'],
    later: ['#0f766e', '#f0fdfa'],
    postgame: ['#4338ca', '#eef2ff'],
    trainer: ['#dc2626', '#fff'],
    interior: ['#0e7490', '#ecfeff'],
    warp: ['#065f46', '#ecfdf5'],
    grotto: ['#7c3aed', '#fff'],
  };

  function _setAtlasInteriorMode(on) {
    const inner = document.querySelector('#atlas-modal .atlas-modal-inner');
    if (inner) {
      inner.classList.toggle('is-interior', !!on);
    }
    const key = document.querySelector('#atlas-modal-key');
    if (key) {
      key.hidden = !on;
      if (!on) {
        key.innerHTML = '';
      }
    }
    if (!on) {
      document.querySelector('#atlas-modal-foot')?.replaceChildren();
    }
    const mb = document.querySelector('#atlas-modal-body');
    if (mb && !on) {
      delete mb.dataset.interior;
    }
  }

  function _interiorPoiSummary(pins) {
    const n = (k) => pins.filter((p) => (Array.isArray(k) ? k.includes(p.k) : p.k === k)).length;
    const t = n('trainer');
    const i = n(['item', 'hidden', 'later', 'postgame']);
    const s = n(['static', 'gift']);
    const parts = [];
    if (t) {
      parts.push(`${t} Trainer${t === 1 ? '' : 's'}`);
    }
    if (i) {
      parts.push(`${i} Item${i === 1 ? '' : 's'}`);
    }
    if (s) {
      parts.push(`${s} Special`);
    }
    return parts.join(' · ');
  }

  function hiModalPin(idx, on) {
    const mb = document.querySelector('#atlas-modal-body');
    if (mb) {
      mb.querySelectorAll(`[data-pi="${idx}"]`).forEach((el) => el.classList.toggle('hi', on));
    }
  }

  function _akRowHtml(p, idx, kind, sub, onclickJs, gymZone) {
    const [bg, fg] = _AK_COLORS[kind] || _AK_COLORS.warp;
    const lbl = cleanPin(p.l || '');
    const code = p.c ? `<span class="ak-code" style="background:${bg};color:${fg}">${esc(p.c)}</span>` : '';
    const itNm = p.it || '';
    const ik = itNm
      ? String(itNm)
          .normalize('NFD')
          .replaceAll(/[\u0300-\u036F]/g, '')
          .toLowerCase()
          .replaceAll(/[^a-z0-9]/g, '')
      : '';
    const ic =
      ik && ITEM_ICONS && ITEM_ICONS[ik]
        ? `<img class="ak-ic" src="${ITEM_ICONS[ik]}" width="24" height="24" decoding="async" alt="">`
        : '';
    const oc = onclickJs || (ik ? `openItemModal('${esc(ik)}')` : '');
    if (p.k === 'static' && oc) {
      return `<button type="button" class="ak-row ak-jump w-full bg-transparent text-left" aria-haspopup="dialog" onclick="${oc}">${code}<b>${esc(lbl)}</b></button>`;
    }
    const cls = oc ? 'ak-row ak-jump' : 'ak-row';
    const title = oc ? `<span class="ak-link"><b>${esc(lbl)}</b></span>` : `<b>${esc(lbl)}</b>`;
    const subEl = sub ? `<span class="ak-sub">${esc(cleanPin(sub))}</span>` : '';
    const hover = gymZone ? `hiZonePin(${gymZone},${idx}` : `hiModalPin(${idx}`;
    return (
      `<div class="${cls}" onmouseenter="${hover},true)" onmouseleave="${hover},false)"${oc ? ` onclick="${oc}"` : ''}>` +
      `${code}${ic}<div>${title}${subEl}</div></div>`
    );
  }

  function buildInteriorKeyHtml(zid) {
    const m = MAPS_META[String(zid)];
    if (!m) {
      return '';
    }
    const pins = m.p || [];
    /** @type {Array<[string, string, (pin: any) => boolean]>} */
    const groups = [
      ['trainer', '⚔ Trainers', (p) => p.k === 'trainer'],
      ['item', '🔴 Item Pickups &amp; NPC Gifts', (p) => p.k === 'item'],
      ['hidden', '✦ Hidden Items  -  Dowsing Machine', (p) => p.k === 'hidden'],
      ['later', '🌊 Return Later  -  Requires HM', (p) => p.k === 'later'],
      ['postgame', '🔒 Return Later  -  Postgame / Story Unlock', (p) => p.k === 'postgame'],
      ['grotto', '🌿 Hidden Grottos', (p) => p.k === 'grotto'],
      ['special', '⭐ Static, Gift &amp; Trade Pokémon', (p) => p.k === 'static' || p.k === 'gift' || p.k === 'trade'],
      ['event', '⚡ Story Events &amp; NPCs', (p) => p.k === 'event'],
      ['interior', '🪜 Stairs, Floors &amp; Rooms', (p) => p.k === 'interior'],
      ['warp', '➜ Exits', (p) => p.k === 'warp'],
    ];
    const secs = [];
    for (const [kind, title, test] of groups) {
      const rows = [];
      pins.forEach((p, idx) => {
        if (!test(p)) {
          return;
        }
        let sub = p.s || '';
        let oc = '';
        if (kind === 'trainer') {
          sub = `${p.f || 'SINGLE'} · ${p.t || ''}`;
        } else if (kind === 'interior' && p.iz) {
          sub = `${p.s ? p.s + ' · ' : ''}Go →`;
        } else if (kind === 'warp') {
          const warpTarget = p.th || (p.tz ? `zone-${p.tz}` : '');
          if (p.iz) {
            sub = 'Open gate map →';
          } else if (warpTarget && warpTarget !== `zone-${m.pz}`) {
            sub = p.tl ? `Jump to ${p.tl} →` : 'Jump to map →';
          } else {
            sub = 'Back to map →';
          }
        } else if (kind === 'later') {
          sub = `Requires ${p.hm || 'HM'}${p.hc ? ` · Unlocks ${p.hc}` : ''}`;
        } else if (kind === 'postgame') {
          sub = `Unlocks ${p.unlock || 'Postgame (Ch. 10)'}`;
        } else if (kind === 'hidden' && !sub) {
          sub = 'Dowsing Machine';
        } else if (kind === 'grotto') {
          sub = 'Jump to Appendix B for HA Spawns & Loot';
        }
        // Same jumpToAtlasPin path as the map markers.
        if (atlasPinIsClickable(zid, idx, p)) {
          oc = `jumpToAtlasPin(${zid},${idx})`;
        }
        rows.push(_akRowHtml(p, idx, kind, sub, oc, m.ba ? zid : undefined));
      });
      if (rows.length > 0) {
        secs.push(
          `<div class="ak-sec"><div class="ak-hdr">${title} (${rows.length})</div><div class="ak-rows">${rows.join('')}</div></div>`,
        );
      }
    }
    if (secs.length === 0) {
      return '<div class="ak-empty">No trainers or items on this floor  -  use the stairs or floor tabs to explore the rest of the building.</div>';
    }
    return secs.join('');
  }

  function _mapAlreadyInlineInGuide(zid) {
    // Gym floors with a boss anchor are inserted as their own walkthrough layouts.
    return Boolean(MAPS_META[String(zid)]?.ba);
  }

  function _interiorNavHtml(zid, skipInlineMaps) {
    const m = MAPS_META[String(zid)];
    if (!m) {
      return '';
    }
    const floors = (m.fl || []).filter((f) => !skipInlineMaps || !_mapAlreadyInlineInGuide(f.z));
    if (floors.length < (skipInlineMaps ? 1 : 2)) {
      return '';
    }
    let h = `<span class="atlas-var-lbl"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-map"/></svg><span>Floor:</span></span>`;
    h += floors
      .map((f) => {
        const fm = MAPS_META[String(f.z)];
        if (!fm) {
          return '';
        }
        const cnt = (fm.p || []).filter((p) => p.k === 'trainer' || p.k === 'item' || p.k === 'hidden').length;
        return `<button type="button" class="atlas-var-btn${Number(f.z) === Number(zid) ? ' active' : ''}" onclick="openInteriorMap(${Number(f.z)})">${esc(f.l)}${cnt ? `<span class="aiv-cnt">${cnt}</span>` : ''}</button>`;
      })
      .join('');
    return h;
  }

  // Old Nimbasa already has a generated walkthrough spread.
  function navigateToGymLayout(zid, map) {
    if (!map.ba && Number(zid) !== OLD_NIMBASA_GYM) return false;
    if (isModalOpen(document.querySelector('#guide-modal'))) closeGuideModal({ animate: false });
    scrollToMapTarget(`zone-${zid}`);
    return true;
  }

  function insertGymLayouts(fragment) {
    for (const slot of fragment.querySelectorAll('[data-gym-layout]')) {
      const zid = Number(slot.dataset.gymLayout);
      const map = MAPS_META[zid];
      if (!map?.ba) continue;
      const floors = _interiorNavHtml(zid, true);
      const portrait = map.w < map.h * 1.15;
      const layout = portrait ? 'rs-body-port' : 'rs-body-land';
      const width = Math.min(map.w, (720 * map.w) / map.h);
      const body =
        zid === 29
          ? casteliaGymRoute()
          : `<div class="rs-body ${layout}" style="--port-w:${width}px">
               <div class="atlas-stage-col">${buildAtlasViewportHtml(zid, true)}</div>
               <div class="atlas-key">${buildInteriorKeyHtml(zid)}</div>
             </div>`;
      slot.outerHTML = replaceUiEmojis(
        `<article class="route-spread mb-3.5" id="zone-${zid}" data-zid="${zid}">
           <div class="rs-main-sec">
             <div class="rs-hdr"><h4 class="rs-title">${esc(map.t)}</h4>
               <a class="bt-orig-link ak-link" href="#${map.ba}">Gym Leader →</a>
             </div>
             ${floors ? `<div class="atlas-var-bar">${floors}</div>` : ''}
             ${body}
           </div>
         </article>`,
      );
    }
  }

  function _interiorFooterHtml(zid, m) {
    const acts = [];
    if (m.pz && MAPS_META[String(m.pz)]) {
      acts.push(
        `<button type="button" class="gm-walk-btn is-sec" onclick="exitInteriorMap(${zid})"><span class="gm-walk-arr is-back" aria-hidden="true">←</span><span>${esc(m.pt || 'Back to map')}</span></button>`,
      );
    }
    return acts.length
      ? `<div class="gm-foot-acts inline-flex min-w-0 flex-wrap items-center justify-end gap-1.5 ml-auto">${acts.join('')}</div>`
      : '';
  }

  function openInteriorMap(zid) {
    if (!coreReady) {
      ensureCoreLoaded().then(() => {
        openInteriorMap(zid);
      });
      return;
    }
    const m = MAPS_META[String(zid)];
    if (!m) {
      return;
    }
    if (navigateToGymLayout(zid, m)) return;
    hideAtlasTip();
    const modal = document.querySelector('#atlas-modal');
    const wasOpen = isModalOpen(modal);
    _setAtlasInteriorMode(true);
    document.querySelector('#atlas-modal-ttl').textContent = m.t || 'Interior';
    const amSub = document.querySelector('#atlas-modal-sub');
    if (amSub) {
      const poi = _interiorPoiSummary(m.p || []);
      amSub.textContent = [m.pt, poi].filter(Boolean).join(' · ');
    }
    const amVars = document.querySelector('#atlas-modal-vars');
    if (amVars) {
      const nh = _interiorNavHtml(zid);
      amVars.innerHTML = replaceUiEmojis(nh || '');
      amVars.hidden = !nh;
    }
    document.querySelector('#atlas-modal-foot').innerHTML = _interiorFooterHtml(zid, m);
    const key = document.querySelector('#atlas-modal-key');
    if (key) {
      key.innerHTML = replaceUiEmojis(buildInteriorKeyHtml(zid));
      key.scrollTop = 0;
    }
    const mb = document.querySelector('#atlas-modal-body');
    mb.dataset.zid = String(zid);
    mb.dataset.interior = '1';
    mb.innerHTML = `<div class="atlas-stage-shell">${buildAtlasViewportHtml(zid)}</div>`;
    if (!wasOpen) {
      modal.className = 'atlas-modal is-open';
      lockBodyScroll();
    }
    if (modal instanceof HTMLDialogElement && !modal.open) {
      modal.showModal();
    }
    appState.atlasLabels = modal.classList.contains('show-labels') || _readMapLayers().labels;
    mb.scrollTop = 0;
    mb.scrollLeft = 0;
    fitAtlasZoom();
    presentDialog(modal);
  }

  function exitInteriorMap(zid) {
    const m = MAPS_META[String(zid)];
    closeAtlasZoom({ animate: false });
    if (m?.pz) {
      scrollToMapTarget('zone-' + m.pz);
    }
  }

  function _flashJumpTarget(el) {
    if (!el) {
      return;
    }
    scrollToAnchor(el, { behavior: scrollBehavior(), centerIfSmall: true, flashClass: 'tr-jump-hi' });
  }

  function scrollToMapTrainer(zid, tid) {
    const modal = document.querySelector('#atlas-modal');
    const mbI = document.querySelector('#atlas-modal-body');
    // Inside a building interior modal: stack the trainer dossier on top and keep the floor map open
    if (
      isModalOpen(modal) &&
      mbI?.dataset.interior === '1' &&
      tid &&
      typeof openTrainerModal === 'function' &&
      getTrainers()[String(tid)]
    ) {
      hideAtlasTip();
      openTrainerModal(String(tid));
      return;
    }
    if (isModalOpen(modal)) {
      closeAtlasZoom({ animate: false });
    }
    hideAtlasTip();
    if (tid && typeof openTrainerModal === 'function' && getTrainers()[String(tid)]) {
      openTrainerModal(String(tid));
      return;
    }
    const el = ensureTargetHydrated(`tr-z${zid}-${tid}`) || document.querySelector(`.rt-card[data-tid="${tid}"]`);
    if (el) {
      _flashJumpTarget(el);
    }
  }

  function scrollToMapBattleEvent(zid, pinIdx) {
    const modal = document.querySelector('#atlas-modal');
    if (isModalOpen(modal)) {
      closeAtlasZoom({ animate: false });
    }
    hideAtlasTip();
    const m = MAPS_META[String(zid)];
    const p = m && m.p && m.p[pinIdx];
    if (!p) {
      return;
    }
    // Prefer a curated walkthrough anchor when the pin was wired at build time
    if (p.ea) {
      scrollToMapTarget(String(p.ea));
      return;
    }
    const raw = cleanPin(p.l || '');
    const who = raw
      .replace(/^.*battle:\s*/i, '')
      .replaceAll('/', ' ')
      .trim()
      .toLowerCase();
    const stop = new Set([
      'worker',
      'team',
      'plasma',
      'grunt',
      'boss',
      'trainer',
      'event',
      'pokémon',
      'pokemon',
      'motorcyclist',
      'musician',
      'cameo',
      'kalos',
      'trio',
      'multi',
      'battle',
      'classroom',
    ]);
    const tokens = who.split(/\s+/).filter((w) => w.length >= 3 && !stop.has(w));
    // Interior modals have no #zone-{zid} spread  -  search the parent overworld zone / whole chapter
    const parentZ = m?.pz ? Number(m.pz) : 0;
    const zoneEl =
      document.getElementById(`zone-${zid}`) || (parentZ ? document.getElementById(`zone-${parentZ}`) : null);
    const ch =
      (zoneEl && zoneEl.closest('section.chapter')) ||
      document.querySelector('#ch-1') ||
      document.querySelector('section.chapter');
    const scope = ch || zoneEl || document;
    const cands = [...scope.querySelectorAll('.mb-card, .rt-card, .boss-spread, .sd-card, .ev-beat-card')];
    let target = null;
    if (tokens.length > 0) {
      target =
        cands.find((c) => tokens.every((t) => c.textContent.toLowerCase().includes(t))) ||
        cands.find((c) => tokens.some((t) => c.textContent.toLowerCase().includes(t)));
    }
    if (!target && zoneEl) {
      target = zoneEl.querySelector('.mb-card, .rs-tr-wrap, .sd-card');
    }
    if (target) {
      _flashJumpTarget(target);
    }
  }

  function scrollToMapTarget(targetId) {
    const modal = document.querySelector('#atlas-modal');
    if (isModalOpen(modal)) {
      closeAtlasZoom({ animate: false });
    }
    hideAtlasTip();
    // Connection / warp jumps must leave the World Map  -  otherwise the guide
    // scrolls underneath an open dialog and the link looks dead.
    if (typeof window.closeWorldMapModal === 'function') {
      try {
        window.closeWorldMapModal();
      } catch {}
    }
    const isBlock =
      targetId.startsWith('zone-') ||
      targetId.startsWith('ch-') ||
      targetId.startsWith('app-') ||
      targetId.startsWith('boss-') ||
      targetId.startsWith('enc-card-') ||
      targetId.startsWith('gift-') ||
      targetId === 'join-avenue';
    scrollToAnchor(targetId, {
      behavior: scrollBehavior(),
      centerIfSmall: !isBlock,
      flashClass: 'warp-jump-hi',
      updateHash: true,
    });
  }

  function scrollToMapZone(tzid) {
    scrollToMapTarget(`zone-${tzid}`);
  }
  // Native <dialog> handles Escape dismissal & top-layer focus trapping automatically!

  // 4-Season Tabs on Encounter Cards (hydrates inactive season <template> on demand!)
  function switchSeason(btn, panelId) {
    const card = btn.closest('.area-card');
    card.querySelectorAll('.st-btn').forEach((b) => b.classList.remove('active'));
    card.querySelectorAll('.st-panel').forEach((p) => p.classList.remove('active'));
    btn.classList.add('active');
    const target = document.querySelector(`#${panelId}`);
    if (target) {
      const tpl = target.querySelector(':scope > template.st-tpl');
      if (tpl) {
        target.append(tpl.content.cloneNode(true));
        tpl.remove();
        hydrateImgsNow(target);
        _syncTrkRoot(target);
      }
      target.classList.add('active');
    }
  }
  const _SEASON_KEYS = ['spring', 'summer', 'autumn', 'winter'];
  let _guideSeason = null;
  function applyGuideSeason(root) {
    if (_guideSeason == null || _guideSeason < 0 || _guideSeason > 3) {
      return;
    }
    const scope = root || document;
    const sStr = String(_guideSeason);
    const sKey = _SEASON_KEYS[_guideSeason];
    scope.querySelectorAll(`.area-card.area-seasonal .st-btn[data-season="${sStr}"]`).forEach((btn) => {
      if (!btn.classList.contains('active') && btn.dataset.panel) {
        switchSeason(btn, btn.dataset.panel);
      }
    });
    scope.querySelectorAll(`.var-switcher .lvar-btn[data-season-key="${sKey}"]`).forEach((btn) => {
      if (!btn.classList.contains('active')) {
        const m = (btn.getAttribute('onclick') || '').match(/switchLocalVar\(this,'([^']+)'\)/);
        if (m && typeof switchLocalVar === 'function') {
          switchLocalVar(btn, m[1]);
        }
      }
    });
  }
  window.setGuideSeason = function setGuideSeason(seasonIdx, opts) {
    const s = Number(seasonIdx);
    if (!Number.isFinite(s) || s < 0 || s > 3) {
      return false;
    }
    const changed = _guideSeason !== s;
    _guideSeason = s;
    appState.season = s;
    document.documentElement.dataset.season = String(s);
    applyGuideSeason(document);
    const zSel = document.querySelector('#zrec-season');
    if (zSel && zSel.value !== String(s)) {
      zSel.value = String(s);
      if (typeof pfRenderZoneRecs === 'function') {
        pfRenderZoneRecs();
      }
    }
    return changed;
  };

  // Route Trainers Filter
  function filterRT(el) {
    const box = el.closest('.rt-details');
    const q = (box.querySelector('.rt-search').value || '').trim().toLowerCase();
    const fmt = box.querySelector('.rt-fmt-sel').value;
    box.querySelectorAll('.rt-card').forEach((c) => {
      const okQ = !q || c.dataset.q.includes(q);
      const okF = !fmt || c.dataset.fmt === fmt;
      c.style.display = okQ && okF ? '' : 'none';
    });
  }

  // Generic Table Search Filter
  function filterTable(inp, tblId) {
    const q = (inp.value || '').trim().toLowerCase();
    const rows = document.querySelectorAll(`#${tblId} tbody tr`);
    rows.forEach((r) => {
      r.style.display = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q) ? '' : 'none';
    });
  }

  // Appendix C PokéMarts & Shops Category + Search Filter (with item match highlighting)
  let MART_CAT = 'all';
  function setMartCat(btn, cat) {
    MART_CAT = cat;
    btn.parentElement.querySelectorAll('[data-mcat]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    filterMarts();
  }
  function filterMarts() {
    const q = ((document.querySelector('#mart-q') || {}).value || '').trim().toLowerCase();
    const hiItem = q.length >= 2;
    document.querySelectorAll('#mart-grid .mart-dir-card').forEach((r) => {
      const okC = MART_CAT === 'all' || r.dataset.mcat === MART_CAT;
      const okQ = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q);
      const show = okC && okQ;
      r.style.display = show ? '' : 'none';
      if (show) {
        r.querySelectorAll('.mart-dir-item').forEach((it) => {
          const hit = hiItem && (it.dataset.iq || '').includes(q);
          it.classList.toggle('is-match', hit);
        });
      }
    });
  }

  // Appendix D Complete Moves Directory Category + Search Filter
  let MV_CAT = 'all';
  function setMoveCat(btn, cat) {
    MV_CAT = cat;
    btn.parentElement.querySelectorAll('[data-mvcat]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    filterMoves();
  }
  function filterMoves() {
    const q = ((document.querySelector('#mv-q') || {}).value || '').trim().toLowerCase();
    document.querySelectorAll('#mv-tbl tbody tr').forEach((r) => {
      const okC = MV_CAT === 'all' || r.dataset.mcat === MV_CAT;
      const okQ = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q);
      r.style.display = okC && okQ ? '' : 'none';
    });
  }

  // Appendix E Legendaries & Gifts Category + Search Filter
  let LEG_CAT = 'all';
  function setLegendCat(btn, cat) {
    LEG_CAT = cat;
    btn.parentElement.querySelectorAll('[data-lcat]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    filterLegends();
  }
  function filterLegends() {
    const q = ((document.querySelector('#leg-q') || {}).value || '').trim().toLowerCase();
    document.querySelectorAll('#leg-grid .dex-card, #leg-grid .leg-card').forEach((r) => {
      const okC = LEG_CAT === 'all' || r.dataset.cat === LEG_CAT;
      const okQ = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q);
      r.style.display = okC && okQ ? '' : 'none';
    });
  }

  let TR_CAT = 'all';
  function setTradeCat(btn, cat) {
    TR_CAT = cat;
    btn.parentElement.querySelectorAll('[data-tcat]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    filterTrades();
  }
  function filterTrades() {
    const q = ((document.querySelector('#tr-q') || {}).value || '').trim().toLowerCase();
    document.querySelectorAll('#tr-grid .trc-card').forEach((r) => {
      const okC = TR_CAT === 'all' || r.dataset.tcat === TR_CAT;
      const okQ = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q);
      r.style.display = okC && okQ ? '' : 'none';
    });
  }
  let KI_CAT = 'all';
  function setKeyItemCat(btn, cat) {
    KI_CAT = cat;
    btn.parentElement.querySelectorAll('[data-kcat]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    filterKeyItems();
  }
  function filterKeyItems() {
    const q = ((document.querySelector('#ki-q') || {}).value || '').trim().toLowerCase();
    document.querySelectorAll('#ki-grid .ki-card').forEach((r) => {
      const okC = KI_CAT === 'all' || r.dataset.kcat === KI_CAT;
      const okQ = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q);
      r.style.display = okC && okQ ? '' : 'none';
    });
  }

  // Interactive 18x18 Type Chart Highlighter
  function initTypeChart() {
    const tbl = document.querySelector('#type-chart');
    if (!tbl || tbl.dataset.tcBound) {
      return;
    }
    tbl.dataset.tcBound = '1';
    let active = null;
    tbl.addEventListener('click', (e) => {
      const th = e.target.closest('th.tc-row, th.tc-col');
      if (!th) {
        return;
      }
      const isRow = th.classList.contains('tc-row');
      const { ti } = th.dataset;
      const key = (isRow ? 'r' : 'c') + ti;
      tbl.querySelectorAll('.tc-hi').forEach((x) => {
        x.classList.remove('tc-hi');
      });
      if (active === key) {
        active = null;
        return;
      }
      active = key;
      th.classList.add('tc-hi');
      tbl.querySelectorAll(isRow ? `td[data-a="${ti}"]` : `td[data-d="${ti}"]`).forEach((td) => {
        td.classList.add('tc-hi');
      });
    });
  }
  initTypeChart();

  function sbarColor(v) {
    if (v >= 120) {
      return '#059669';
    }
    if (v >= 95) {
      return '#16a34a';
    }
    if (v >= 75) {
      return '#ca8a04';
    }
    if (v >= 55) {
      return '#ea580c';
    }
    return '#dc2626';
  }

  const EGG_GROUPS = [
    ' - ',
    'Monster',
    'Water 1',
    'Bug',
    'Flying',
    'Field',
    'Fairy',
    'Grass',
    'Human-Like',
    'Water 3',
    'Mineral',
    'Amorphous',
    'Water 2',
    'Ditto',
    'Dragon',
    'Undiscovered',
  ];
  const EXP_GROUPS = [
    'Medium Fast (1,000,000)',
    'Erratic (600,000)',
    'Fluctuating (1,640,000)',
    'Medium Slow (1,059,860)',
    'Fast (800,000)',
    'Slow (1,250,000)',
  ];
  const DEF_AB_NOTES = {
    levitate: 'Levitate grants Ground immunity (0×).',
    flashfire: 'Flash Fire grants Fire immunity (0×) and boosts Fire moves.',
    waterabsorb: 'Water Absorb grants Water immunity (0×) and restores 25% HP.',
    stormdrain: 'Storm Drain grants Water immunity (0×) and boosts Sp. Atk.',
    dryskin: 'Dry Skin grants Water immunity (0×) but makes Fire 1.25× stronger.',
    voltabsorb: 'Volt Absorb grants Electric immunity (0×) and restores 25% HP.',
    lightningrod: 'Lightning Rod grants Electric immunity (0×) and boosts Sp. Atk.',
    motordrive: 'Motor Drive grants Electric immunity (0×) and boosts Speed.',
    sapsipper: 'Sap Sipper grants Grass immunity (0×) and boosts Attack.',
    eartheater: 'Earth Eater grants Ground immunity (0×) and restores 25% HP.',
    wellbakedbody: 'Well-Baked Body grants Fire immunity (0×) and sharply boosts Defense.',
    thickfat: 'Thick Fat halves Fire and Ice damage taken.',
    heatproof: 'Heatproof halves Fire damage taken.',
    waterbubble: 'Water Bubble halves Fire damage taken and doubles Water power.',
    purifyingsalt: 'Purifying Salt halves Ghost damage taken and blocks status.',
    filter: 'Filter reduces super-effective damage taken by 25%.',
    solidrock: 'Solid Rock reduces super-effective damage taken by 25%.',
    prismarmor: 'Prism Armor reduces super-effective damage taken by 25%.',
    fluffy: 'Fluffy halves contact damage but doubles Fire damage taken.',
    wonderguard: 'Wonder Guard blocks all non-super-effective direct attacks.',
  };

  function calcStatRange(base, lv, isHp) {
    if (isHp) {
      if (base === 1) {
        return [1, 1];
      }
      const mn = Math.floor((2 * base * lv) / 100) + lv + 10;
      const mx = Math.floor(((2 * base + 31 + 63) * lv) / 100) + lv + 10;
      return [mn, mx];
    }
    const mn = Math.floor((Math.floor((2 * base * lv) / 100) + 5) * 0.9);
    const mx = Math.floor((Math.floor(((2 * base + 31 + 63) * lv) / 100) + 5) * 1.1);
    return [mn, mx];
  }

  function formatGenderHtml(gr) {
    if (gr === 255) {
      return '<div class="bp-val bp-muted">Genderless</div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">Unknown gender</div>';
    }
    if (gr === 0) {
      return '<div class="bp-val text-blue-700! dark:text-blue-400!">100% ♂ Male</div><div class="gen-bar-wrap min-h-[15px] flex items-center"><div class="gen-bar"><div class="gen-m w-full!"></div></div></div>';
    }
    if (gr === 254) {
      return '<div class="bp-val text-pink-600! dark:text-pink-400!">100% ♀ Female</div><div class="gen-bar-wrap min-h-[15px] flex items-center"><div class="gen-bar"><div class="gen-f w-full!"></div></div></div>';
    }
    const fPct = Math.round((gr / 254) * 1000) / 10;
    const mPct = Math.round((100 - fPct) * 10) / 10;
    return (
      `<div class="bp-val"><span class="text-blue-700 dark:text-blue-400">${mPct}% ♂</span> / <span class="text-pink-600 dark:text-pink-400">${fPct}% ♀</span></div>` +
      `<div class="gen-bar-wrap min-h-[15px] flex items-center"><div class="gen-bar"><div class="gen-m" style="width:${mPct}%"></div><div class="gen-f" style="width:${fPct}%"></div></div></div>`
    );
  }

  function renderEvoNodeHtml(pidx, curI, edge, showBase) {
    const mon = DEX_BY_I[pidx];
    if (!mon) {
      return '';
    }
    const spr = MON_IMG[mon.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
    const curCls = pidx === curI ? ' evo-cur' : '';
    const megaCls = mon.m ? ' evo-mega' : '';
    const numTag = mon.m ? 'MEGA' : `#${String(mon.d).padStart(3, '0')}`;
    let reqHtml = '';
    if (edge) {
      const [, cond, ik, isMega] = edge;
      const whData = getWildHeldSync();
      let effIk = ik || '';
      if (!effIk && whData && whData.evoItems) {
        const normCond = String(cond || '')
          .toLowerCase()
          .replaceAll(/[^a-z0-9]/g, '');
        for (const ek of Object.keys(whData.evoItems)) {
          if (normCond.includes(ek)) {
            effIk = ek;
            break;
          }
        }
      }
      const evoHint = effIk && whData?.evoItems?.[effIk] ? whData.evoItems[effIk][1] : '';
      const ic =
        effIk && ITEM_ICONS[effIk] ? `<img src="${ITEM_ICONS[effIk]}" alt="">` : isMega ? '<span>◆</span>' : '';
      const reqCls = isMega ? 'evo-req mega-req' : 'evo-req';
      const itemAttr =
        effIk && ITEMS_DB[effIk]
          ? ` class="${reqCls} clk-inline" data-item-link="${esc(effIk)}" title="Click for item location &amp; price: ${esc(cond)}${evoHint ? ` · ${esc(evoHint)}` : ''}"`
          : ` class="${reqCls}" title="${esc(cond)}${evoHint ? ` · Where to find: ${esc(evoHint)}` : ''}"`;
      reqHtml = `<div${itemAttr}>${ic}<span class="evo-req-txt min-w-0">${esc(cond)}</span></div>`;
    } else if (showBase) {
      reqHtml = `<div class="evo-req evo-req-base">BASE</div>`;
    }
    return (
      `<div class="evo-node${curCls}${megaCls}" data-dex="${mon.i}" title="Click to view ${esc(mon.n)}">${
        reqHtml
      }<div class="evo-body">` +
      `<img class="evo-spr w-13 h-13 object-contain [image-rendering:pixelated] shrink-0" src="${spr}" alt="${esc(mon.n)}">` +
      `<div class="evo-info">` +
      `<div class="evo-meta-row flex items-center justify-between gap-1"><span class="evo-num">${numTag}</span><span class="evo-bst text-[9px] font-extrabold text-slate-600 bg-slate-100 rounded-[5px] py-px px-[5px] whitespace-nowrap">BST ${mon.st[6]}</span></div>` +
      `<div class="evo-nm text-[12px] font-black text-slate-900 leading-[1.18] whitespace-nowrap overflow-hidden text-ellipsis">${esc(mon.n)}</div>` +
      `<div class="evo-types">${mon.t.map(tpill).join('')}</div>` +
      `</div></div></div>`
    );
  }

  function renderEvoConnHtml(edge) {
    const isMega = edge?.[3];
    return `<div class="evo-conn${isMega ? ' mega-conn' : ''}" aria-hidden="true">→</div>`;
  }

  function renderEvoSubtree(pidx, curI, visited, inEdge) {
    if (visited.has(pidx) || !DEX_BY_I[pidx]) {
      return '';
    }
    visited.add(pidx);
    const nodeHtml = renderEvoNodeHtml(pidx, curI, inEdge || null, !inEdge);
    const edges = (EVO_EDGES[String(pidx)] || []).filter((e) => DEX_BY_I[e[0]] && !visited.has(e[0]));
    if (edges.length === 0) {
      return nodeHtml;
    }
    if (edges.length === 1) {
      return nodeHtml + renderEvoConnHtml(edges[0]) + renderEvoSubtree(edges[0][0], curI, visited, edges[0]);
    }
    const allLeaf = edges.every(
      (e) => !(EVO_EDGES[String(e[0])] || []).some((ce) => DEX_BY_I[ce[0]] && !visited.has(ce[0])),
    );
    const isWide = edges.length >= 4 && allLeaf;
    const wideCls = isWide ? ' wide' : '';
    const leadConn = isWide ? renderEvoConnHtml(edges[0]) : '';
    const branchRows = edges
      .map(
        (e) =>
          `<div class="evo-branch-row flex items-center gap-0">${renderEvoConnHtml(e)}${renderEvoSubtree(e[0], curI, new Set(visited), e)}</div>`,
      )
      .join('');
    return `${nodeHtml + leadConn}<div class="evo-branches${wideCls}">${branchRows}</div>`;
  }

  function _hasEvoFamily(pidx) {
    const roots = new Set();
    const seenUp = new Set();
    const stack = [pidx];
    while (stack.length > 0) {
      const cur = stack.pop();
      if (seenUp.has(cur)) {
        continue;
      }
      seenUp.add(cur);
      const pars = (EVO_PARENTS[cur] || []).filter((x) => DEX_BY_I[x]);
      if (pars.length === 0) {
        roots.add(cur);
      } else {
        pars.forEach((pr) => stack.push(pr));
      }
    }
    return [...roots].some((r) => (EVO_EDGES[String(r)] || []).length > 0);
  }

  function _shortDexFormLabel(fullNm, baseNm) {
    if (!fullNm) {
      return '';
    }
    if (fullNm === baseNm) {
      return 'Base';
    }
    if (baseNm && fullNm.startsWith(`${baseNm} `)) {
      let rest = fullNm.slice(baseNm.length + 1).trim();
      if (rest.startsWith('(') && rest.endsWith(')')) {
        rest = rest.slice(1, -1).trim();
      }
      return rest || fullNm;
    }
    if (baseNm && fullNm.startsWith(`Mega ${baseNm}`)) {
      const tail = fullNm.slice(`Mega ${baseNm}`.length).trim();
      return tail ? `Mega ${tail}` : 'Mega';
    }
    if (baseNm && fullNm.endsWith(` ${baseNm}`)) {
      const pre = fullNm.slice(0, fullNm.length - baseNm.length - 1).trim();
      if (pre) {
        return pre;
      }
    }
    return fullNm;
  }

  function renderDexNavBars(p, tm) {
    return '';
  }

  function renderEvoChain(pidx) {
    // Walk up EVO_PARENTS to find root ancestor(s) of this evolutionary line
    const roots = new Set();
    const seenUp = new Set();
    const stack = [pidx];
    while (stack.length > 0) {
      const cur = stack.pop();
      if (seenUp.has(cur)) {
        continue;
      }
      seenUp.add(cur);
      const pars = (EVO_PARENTS[cur] || []).filter((x) => DEX_BY_I[x]);
      if (pars.length === 0) {
        roots.add(cur);
      } else {
        pars.forEach((pr) => stack.push(pr));
      }
    }
    const hasAnyEdge = [...roots].some((r) => (EVO_EDGES[String(r)] || []).length > 0);
    if (!hasAnyEdge) {
      return (
        `<div class="evo-sec dex-full">` +
        `<div class="evo-sec-hdr text-[11.5px] font-black text-slate-900 uppercase tracking-[.04em] mb-[9px] flex justify-between items-center gap-2 flex-wrap"><span>🧬 Evolution Chain</span><span class="text-[10.5px] text-slate-600 dark:text-zinc-300 font-bold">Single-stage Pokémon  -  does not evolve</span></div>` +
        `<div class="evo-tree">${renderEvoNodeHtml(pidx, pidx, null, false)}</div></div>`
      );
    }
    const treesHtml = `<div class="evo-roots flex flex-wrap items-center gap-y-2.5 gap-x-4.5">${Array.from(roots)
      .map((r) => `<div class="evo-tree">${renderEvoSubtree(r, pidx, new Set(), null)}</div>`)
      .join('')}</div>`;
    return (
      `<div class="evo-sec dex-full">` +
      `<div class="evo-sec-hdr text-[11.5px] font-black text-slate-900 uppercase tracking-[.04em] mb-[9px] flex justify-between items-center gap-2 flex-wrap"><span>🧬 Evolution Chain</span><span class="text-[10.5px] text-muted-foreground font-bold">Click any Pokémon or Evolution Item for full details</span></div>` +
      `<div class="sc-shell sc-shell-flush evo-scroll-shell"><div class="evo-scroll sc-mask-x">${treesHtml}</div></div></div>`
    );
  }

  // Share one grid cell across forms. Only the selected content is exposed,
  // but the tallest variant sizes the cell at the current width and locale.
  function formSlot([current, ...others], classes = '') {
    const variants = new Set(others);
    variants.delete(current);
    variants.delete('');
    if (!variants.size && !current) return '';
    const layer = (html, hidden) =>
      `<div class="min-w-0 [grid-area:1/1] ${classes}"${hidden ? ' inert aria-hidden="true" style="visibility:hidden"' : ''}>${html}</div>`;
    return `<div class="grid min-w-0">${layer(current, false)}${[...variants].map((html) => layer(html, true)).join('')}</div>`;
  }

  function typeDefContent(p) {
    const g4 = [];
    const g2 = [];
    const gh = [];
    const gq = [];
    const g0 = [];
    for (let atk = 0; atk < TYPES.length; atk++) {
      let mult = 1;
      for (const def of p.t) {
        mult *= TYPE_EFF[atk][def];
      }
      if (mult === 0) {
        g0.push(atk);
      } else if (mult >= 4) {
        g4.push(atk);
      } else if (mult >= 2) {
        g2.push(atk);
      } else if (mult <= 0.25) {
        gq.push(atk);
      } else if (mult < 1) {
        gh.push(atk);
      }
    }
    const row = (lbl, tip, cls, arr) =>
      arr.length > 0
        ? `<div class="bp-eff-row flex items-start gap-[7px] py-px px-0 [border-bottom:0] flex-nowrap"><span class="bp-eff-tag ${cls}" title="${tip}">${lbl}</span><div class="bp-eff-chips flex flex-wrap gap-1 items-center min-w-0 pt-px">${arr.map(tpill).join('')}</div></div>`
        : '';
    const weakRows =
      row('4×', 'Quadruple damage taken', 'bp-eff-4x', g4) + row('2×', 'Double damage taken', 'bp-eff-2x', g2);
    const resRows =
      row('½×', 'Half damage taken', 'bp-eff-half', gh) +
      row('¼×', 'Quarter damage taken', 'bp-eff-qtr', gq) +
      row('0×', 'Immune  -  no damage taken', 'bp-eff-0x', g0);
    const weakHtml = `<div class="bp-eff-col-hdr is-weak">Weaknesses</div>${weakRows || '<div class="bp-eff-none">None</div>'}`;
    const resHtml = `<div class="bp-eff-col-hdr is-res">Resistances &amp; Immunities</div>${
      resRows || '<div class="bp-eff-none">None</div>'
    }`;
    const abNotes = [];
    (p.ab || []).forEach((a) => {
      if (!a || a === '--') {
        return;
      }
      const ak = a.toLowerCase().replaceAll(/[^a-z0-9]/g, '');
      if (DEF_AB_NOTES[ak] && !abNotes.includes(DEF_AB_NOTES[ak])) {
        abNotes.push(DEF_AB_NOTES[ak]);
      }
    });
    const abBox =
      abNotes.length > 0
        ? `<div class="bp-eff-ab flex items-center gap-1.5 text-[11px] text-blue-900 bg-slate-50 [border-top:1px_solid_#e2e8f0] [border-left:0] [border-right:0] [border-bottom:0] rounded-none py-1.5 px-[11px] mt-0 leading-[1.35]">⚡ <span><b>Ability:</b> ${abNotes.map(esc).join(' · ')}</span></div>`
        : '';
    return { weakHtml, resHtml, abBox };
  }

  function renderTypeDefTable(forms) {
    const panels = forms.map(typeDefContent);
    const column = (key) =>
      `<div class="bp-eff-col py-[9px] px-[11px] min-w-0">${formSlot(
        panels.map((panel) => panel[key]),
        'flex flex-col gap-1.5',
      )}</div>`;
    return (
      `<div class="bp-eff-box bg-white [border:1px_solid_#cbd5e1] rounded-[10px] overflow-hidden shrink-0"><div class="bp-eff-grid">` +
      column('weakHtml') +
      column('resHtml') +
      `</div>${formSlot(panels.map((panel) => panel.abBox))}</div>`
    );
  }

  function renderDexSheet(p, tm, activeTab, initShiny = Boolean(tm?.sh)) {
    const snames = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
    const isGift = Boolean(tm?.kind === 'gift');
    const isStatic = Boolean(tm?.kind === 'static');
    const isEncounterMon = isGift || isStatic;
    const isFixedTm = Boolean(tm && !isEncounterMon && Array.isArray(tm.st));
    const evTot = isFixedTm ? (tm.ev || []).reduce((a, b) => a + b, 0) : 0;
    const statRows = snames
      .map((sn, i) => {
        const v = tm && Array.isArray(tm.bs) ? tm.bs[i] : p.st[i];
        const pct = Math.min(100, Math.round((v / 180) * 100));
        if (isFixedTm) {
          const nCls = i === tm.pi ? ' st-plus' : i === tm.mi ? ' st-minus' : '';
          const nArr = i === tm.pi ? '▲' : i === tm.mi ? '▼' : '';
          const ivEv = tm.ev[i] > 0 ? `<b>${tm.ev[i]}&nbsp;EV</b> · ${tm.iv[i]}&nbsp;IV` : `${tm.iv[i]}&nbsp;IV`;
          return (
            `<tr><td><b>${sn}</b></td><td class="num"><b>${v}</b></td>` +
            `<td class="w-[38%]"><div class="sbar-track h-[9px] bg-slate-100 rounded-full overflow-hidden"><div class="sbar-fill" style="width:${pct}%;background:${sbarColor(v)}"></div></div></td>` +
            `<td class="num st-act${nCls}">${tm.st[i]}${nArr}</td><td class="num st-ivev">${ivEv}</td></tr>`
          );
        }
        if (isEncounterMon) {
          const [mLv, xLv] = encounterStatRange(v, tm.lv || 1, i === 0, Boolean(tm.perfectIvs));
          const lvTxt = mLv === xLv ? String(mLv) : `${mLv}–${xLv}`;
          const [m100, x100] = calcStatRange(v, 100, i === 0);
          return (
            `<tr><td><b>${sn}</b></td><td class="num"><b>${v}</b></td>` +
            `<td class="w-[42%]"><div class="sbar-track h-[9px] bg-slate-100 rounded-full overflow-hidden"><div class="sbar-fill" style="width:${pct}%;background:${sbarColor(v)}"></div></div></td>` +
            `<td class="num st-act">${lvTxt}</td><td class="num">${m100}–${x100}</td></tr>`
          );
        }
        const [m50, x50] = calcStatRange(v, 50, i === 0);
        const [m100, x100] = calcStatRange(v, 100, i === 0);
        return (
          `<tr><td><b>${sn}</b></td><td class="num"><b>${v}</b></td>` +
          `<td class="w-[42%]"><div class="sbar-track h-[9px] bg-slate-100 rounded-full overflow-hidden"><div class="sbar-fill" style="width:${pct}%;background:${sbarColor(v)}"></div></div></td>` +
          `<td class="num">${m50}–${x50}</td><td class="num">${m100}–${x100}</td></tr>`
        );
      })
      .join('');
    const statThead = isFixedTm
      ? `<tr><th>Stat</th><th class="num">Base</th><th>Distribution</th><th class="num">Lv&nbsp;${tm.lv}</th><th class="num">EV / IV</th></tr>`
      : isEncounterMon
        ? `<tr><th>Stat</th><th class="num">Base</th><th>Distribution</th><th class="num">Lv&nbsp;${tm.lv || 1}</th><th class="num">Lv 100</th></tr>`
        : `<tr><th>Stat</th><th class="num">Base</th><th>Distribution</th><th class="num">Lv 50</th><th class="num">Lv 100</th></tr>`;
    const statTotSub = isFixedTm
      ? `${tm.mg ? 'Mega Form · ' : ''}${esc(tm.nat)} Nature · ${evTot}&nbsp;EVs · IVs ${tm.iv.join('/')}`
      : isGift
        ? `Lv ${tm.lv || 1} Gift · ${tm.perfectIvs ? '6×31 IV' : '0–31 IV'} · 0 EV · Random Nature (−/+10%)`
        : isStatic
          ? `Lv ${tm.lv || '?'} encounter · 0–31 IV · 0 EV · Random Nature (−/+10%)`
          : `Min: 0 IV / 0 EV / −Nature · Max: 31 IV / 252 EV / +Nature`;
    const bstVal = tm && Array.isArray(tm.bs) ? tm.bs.reduce((a, b) => a + b, 0) : p.st[6];
    const bstDelta = p.st[6] - p.ob;
    const bstStr =
      !tm && bstDelta !== 0
        ? `${p.ob} → <b>${p.st[6]}</b> <span style="color:${bstDelta > 0 ? '#15803d' : '#dc2626'}">(${bstDelta > 0 ? '+' : ''}${bstDelta})</span>`
        : `<b>${bstVal}</b>`;
    const siblings = DEX_BY_DEXNUM[p.d] || [];
    const forms = [p, ...siblings.filter((form) => form.i !== p.i)];
    const retypePill = formSlot(
      forms.map((form) =>
        form.r
          ? `<span class="dex-retype-inline" title="Updated typing in Redux  -  originally ${form.ot.map((ti) => TYPES[ti]).join(' / ')}">✨ Was ${form.ot.map(tpill).join('')}</span>`
          : '',
      ),
    );

    // Biology / Training / Breeding Infobox (Always pinned on Modal Footer!)
    const bi = p.bi || [0, 0, 0, 0, 70, 0, 127, 20, 0, 0, 'None', []];
    const [ht, wt, cr, bx, fr, xg, gr, ec, eg1, eg2, evy, witems] = bi;
    const eggStr = eg1 === eg2 ? EGG_GROUPS[eg1] || ' - ' : `${EGG_GROUPS[eg1] || ' - '} / ${EGG_GROUPS[eg2] || ' - '}`;
    const wildItHtml =
      witems && witems.length > 0
        ? `<div class="bp-wild-list">${witems
            .map(([wnm, wpct, wik]) => {
              const ic = ITEM_ICONS[wik]
                ? `<img src="${ITEM_ICONS[wik]}" class="size-[15px] [image-rendering:pixelated] shrink-0">`
                : '';
              return `<span class="bp-wild-it clk-inline" data-item-link="${esc(wik)}">${ic}<span>${esc(wnm)}</span> <span class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">(${wpct})</span></span>`;
            })
            .join('')}</div>${
            witems.length === 1
              ? '<div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">Wild encounter drop</div>'
              : ''
          }`
        : '<div class="bp-val bp-muted">None</div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">No wild drops</div>';
    const catchPct = cr > 0 ? Math.min(100, Math.round((cr / 765) * 1000) / 10) : 0;
    const infoboxHtml =
      `<div class="bp-infobox grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-px bg-slate-300 [border:1px_solid_#cbd5e1] rounded-[10px] overflow-hidden">` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Biology</div><div class="bp-val">${(ht / 10).toFixed(1)} m · ${(wt / 10).toFixed(1)} kg</div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">${esc(p.ct || 'Pokémon')}</div></div>` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Catch Rate &amp; EXP</div><div class="bp-val" title="Catch Rate ${cr} (~${catchPct}% with a Poké Ball at full HP)">Rate ${cr} <span class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">(~${catchPct}% <span class="bp-ball-pre">Poké </span>Ball)</span></div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">EXP <b>${bx}</b> · Friendship <b>${fr}</b></div></div>` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Training &amp; Growth</div><div class="bp-val">EV: ${esc(evy)}</div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">${esc(EXP_GROUPS[xg] || 'Medium Fast')}</div></div>` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Gender Ratio</div>${formatGenderHtml(gr)}</div>` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Breeding</div><div class="bp-val">${esc(eggStr)}</div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">${ec} Cycles (~${(ec * 256).toLocaleString()} steps)</div></div>` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Wild Held Items</div>${wildItHtml}</div>` +
      `</div>`;

    // Obtainability (clickable chips inside 📍 Find tab)
    let locHtml = '';
    const fmtLocChip = (raw) => {
      const full = String(raw || '').trim();
      const segs = full.split('||');
      const s = (segs[0] || '').trim();
      let tip = '';
      let anc = '';
      for (let i = 1; i < segs.length; i++) {
        const sg = (segs[i] || '').trim();
        if (sg.startsWith('#')) {
          anc = sg.slice(1);
        } else if (sg) {
          tip = sg;
        }
      }
      const encounter = staticLocation(full);
      if (encounter) {
        return `<button type="button" class="gm-loc-chip gm-loc-special gm-loc-link" data-static-id="${p.i}" data-zone="${esc(encounter.zone)}" data-level="${encounter.level}" aria-haspopup="dialog">${esc(s)}</button>`;
      }
      if (anc) {
        anc = resolveDexSpecialAnchor(anc, s, tip);
      }
      const tipTxt = tip || s;
      const tipAttr = tipTxt ? ` title="${esc(tipTxt)}${anc ? ' · Click to jump to guide' : ''}"` : '';
      const jumpAttr = anc ? ` data-guide-jump="${esc(anc)}"` : '';
      const linkCls = anc ? ' gm-loc-link' : '';
      const isSpec =
        /^[⭐🎁🤝🟣💎⚡✨🌿🥚🌌🧬👑☄🌺🪞⚔🎵🏺☀🌙🛡🎭🌟]/u.test(s) ||
        /^(?:Static|Gift|Trade|Grotto|Hidden Grotto|Starter|Boss)/i.test(s);
      const chip = (content) => {
        const classes = `gm-loc-chip${isSpec ? ' gm-loc-special' : ''}${linkCls}`;
        return anc
          ? `<button type="button" class="${classes}"${jumpAttr}${tipAttr}>${content}</button>`
          : `<span class="${classes}"${tipAttr}>${content}</span>`;
      };
      const parts = s.split(/\s+[ - –]\s+/);
      if (parts.length >= 2) {
        return chip(
          `<b>${esc(parts[0])}</b> <span class="gm-loc-meta text-[10.5px] text-sky-700 font-bold min-w-0">${esc(parts.slice(1).join(' · '))}</span>`,
        );
      }
      const m =
        !isSpec &&
        /^(.*?)\s*\(((?:GRASS|DARK GRASS|SHIMMER|SURF|RIPPLE SURF|SUPER ROD|RIPPLE ROD|FISHING|CAVE|DUST|SHADOW|BRIDGE|HEADBUTT)[^)]*)\)$/i.exec(
          s,
        );
      if (m) {
        return chip(
          `<b>${esc(m[1])}</b> <span class="gm-loc-meta text-[10.5px] text-sky-700 font-bold min-w-0">${esc(m[2])}</span>`,
        );
      }
      return chip(`${esc(s)}`);
    };
    if (p.lc.length > 0) {
      locHtml = `<div class="gm-chip-wrap">${p.lc.map(fmtLocChip).join('')}</div>`;
    } else {
      const pars = (EVO_PARENTS[p.i] || []).map((pi) => DEX_BY_I[pi]).filter(Boolean);
      if (pars.length > 0) {
        locHtml = `<div class="text-[12px] text-slate-700 dark:text-zinc-300">Evolve from: ${pars.map((pr) => `<span class="clk-inline text-blue-700! dark:text-blue-400! font-extrabold!" data-dex="${pr.i}">${esc(pr.n)}</span>`).join(' / ')}</div>`;
      } else {
        locHtml =
          '<div class="text-[11.5px] text-slate-600 dark:text-zinc-300">Special event, gift, or Mega form - see Evolution Chain &amp; Chapter Guide.</div>';
      }
    }

    // Notable Trainer Appearances (compact shortened chips inside 📍 Find tab)
    const _shortTrName = (s) => {
      let x = String(s || '').trim();
      x = x
        .replaceAll(/\s*\([^)]*\)/g, '')
        .replace(/\s*[ - –-]\s+.*$/, '')
        .trim();
      return x.length > 24 ? `${x.slice(0, 22).trim()}…` : x;
    };
    const _shortTrLoc = (s) => {
      let x = String(s || '').trim();
      x = x
        .replaceAll(/\s*\([^)]*\)/g, '')
        .replace(/\s*[ - –]\s+.*$/, '')
        .replace(/\s*·\s*Sub-Area\s*\/\s*Interior/i, '')
        .trim();
      const parts = x.split(/\s*·\s*/);
      x = parts[0] || x;
      return x.length > 22 ? `${x.slice(0, 20).trim()}…` : x;
    };
    // A trainer fielding Mega Scizor still fields Scizor: fold Mega-form appearances into the base species' list
    const _bossByPidx = getBossByPidx();
    const _megaIds = new Set((EVO_EDGES[String(p.i)] || []).filter((e) => e[3] && DEX_BY_I[e[0]]).map((e) => e[0]));
    const trApps = [
      ...(_bossByPidx[p.i] || []),
      ...(_megaIds.size > 0 ? [..._megaIds].flatMap((mi) => _bossByPidx[mi] || []) : []),
    ]
      .sort((a, b) => (b[6] || 0) - (a[6] || 0) || a[3] - b[3])
      .slice(0, 24);
    const _megaTmks = new Set(
      _megaIds.size > 0 ? [..._megaIds].flatMap((mi) => (_bossByPidx[mi] || []).map((a) => a[0])) : [],
    );
    const trAppHtml =
      trApps.length > 0
        ? `<div class="dex-find-sec flex flex-col gap-1.5"><div class="bp-sec-hdr text-[12px] font-black text-slate-900 [margin:12px_0_5px] flex items-center justify-between gap-1.5 flex-wrap"><span>⚔ Notable Trainer Appearances (${trApps.length})</span><span class="text-[10px] text-slate-600 dark:text-zinc-300">Click for loadout &amp; Calc</span></div>` +
          `<div class="gm-chip-wrap">${trApps
            .map(([tmk, , trn, lv, loc, sprIdx]) => {
              const sImg =
                sprIdx >= 0 && TR_SPR_IMG[String(sprIdx)]
                  ? `<img src="${TR_SPR_IMG[String(sprIdx)]}" width="22" height="22" alt="">`
                  : '';
              const sNm = _shortTrName(trn);
              const sLoc = _shortTrLoc(loc);
              const locBit = sLoc
                ? ` <span class="gm-tr-chip-loc text-slate-500 text-[10.5px] font-semibold whitespace-nowrap overflow-hidden text-ellipsis min-w-0 max-w-[145px]">· ${esc(sLoc)}</span>`
                : '';
              const fullTip = `${trn} (Lv ${lv})${loc ? ` · ${loc}` : ''}  -  Open this loadout (Calc available)`;
              const megaBit = _megaTmks.has(tmk)
                ? ' <span class="gm-tr-chip-mega text-[9.5px] font-black tracking-[.04em] uppercase text-[#6d28d9] bg-[#ede9fe] [border:1px_solid_#ddd6fe] rounded-full py-0 px-1.5 leading-[15px] whitespace-nowrap shrink-0" title="Mega Evolves in battle">Mega</span>'
                : '';
              return `<span class="gm-mon-chip gm-tr-chip" data-trmon="${esc(tmk)}" title="${esc(fullTip)}">${sImg}<b>${esc(sNm)}</b> <span class="gm-tr-chip-lv text-sky-700 whitespace-nowrap shrink-0">Lv&nbsp;${lv}</span>${megaBit}${locBit}</span>`;
            })
            .join('')}</div></div>`
        : '';

    // Active 4-move loadout (integrated seamlessly as first tab when opened from a trainer battle or Mystery Gift!)
    let actMoveRows = '';
    let tmLoadoutHtml = '';
    const hasActMvs = Boolean(tm && (tm.mvs || []).length > 0);
    if (tm) {
      const abKey = (tm.ab || '').toLowerCase().replaceAll(/[^a-z0-9]/g, '');
      const abRec = ABILITIES_DB[abKey];
      const itKey = tm.itKey || (tm.it || '').toLowerCase().replaceAll(/[^a-z0-9]/g, '');
      const itRec = ITEMS_DB[itKey];
      const itIc = ITEM_ICONS[itKey]
        ? `<img src="${ITEM_ICONS[itKey]}" class="size-[16px] [image-rendering:pixelated] align-middle mr-1">`
        : '';
      const abLbl = isGift
        ? tm.isHa
          ? 'Hidden Ability'
          : 'Gift Ability'
        : isStatic
          ? 'Species Ability'
          : 'Active Ability';
      const abDescHtml =
        !isGift && abRec?.[1] ? `<div class="dex-tm-desc" title="${esc(abRec[1])}">${esc(abRec[1])}</div>` : '';
      const itDescHtml =
        !isGift && itRec?.[3] ? `<div class="dex-tm-desc" title="${esc(itRec[3])}">${esc(itRec[3])}</div>` : '';
      const abChip = tm.ab
        ? `<div class="dex-tm-chip dex-tm-ab-cell"${abRec?.[1] ? ` title="${esc(abRec[1])}"` : ''}><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-slate-500 block mb-0 leading-[1.15]">${abLbl}</span><span class="clk-inline dex-tm-ab" data-ab-link="${esc(abKey)}">${tm.isHa ? 'HA: ' : ''}${esc(tm.ab)}</span>${abDescHtml}</div>`
        : '';
      const itChip = `<div class="dex-tm-chip"${itRec?.[3] ? ` title="${esc(itRec[3])}"` : ''}><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-slate-500 block mb-0 leading-[1.15]">Held Item</span>${
        tm.it
          ? `<span class="clk-inline dex-tm-it" data-item-link="${esc(itKey)}">${itIc}${esc(tm.it)}</span>${itDescHtml}`
          : `<span class="text-slate-600 dark:text-zinc-300 font-bold">None</span>`
      }</div>`;
      if (isGift) {
        const ballKey = tm.ballKey || '';
        const ballIc =
          ballKey && ITEM_ICONS[ballKey]
            ? `<img src="${ITEM_ICONS[ballKey]}" class="size-[14px] [image-rendering:pixelated] align-middle mr-[3px]">`
            : '';
        const otMainRaw = tm.otName
          ? `OT: ${tm.otName}${tm.trainerId ? ` · ID ${String(tm.trainerId).padStart(5, '0')}` : ''}`
          : tm.isEgg
            ? 'Hatches as Your OT'
            : 'Special Distribution';
        const ballPart = tm.ball
          ? ITEMS_DB[ballKey]
            ? `<span class="clk-inline font-extrabold!" data-item-link="${esc(ballKey)}">${ballIc}${esc(tm.ball)}</span>`
            : `<b>${ballIc}${esc(tm.ball)}</b>`
          : `<b>${esc(otMainRaw)}</b>`;
        const giftExtraRaw = [tm.ball ? otMainRaw : '', tm.perfectIvs ? '6×31 IV' : '', tm.isEgg ? 'Egg' : '']
          .filter(Boolean)
          .join(' · ');
        const distTip = [
          tm.ball,
          otMainRaw,
          tm.sh ? 'Shiny' : '',
          tm.perfectIvs ? '6×31 IV' : '',
          tm.isEgg ? 'Mystery Egg' : '',
        ]
          .filter(Boolean)
          .join(' · ');
        const distChip = `<div class="dex-tm-chip" title="${esc(distTip)}"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-slate-500 block mb-0 leading-[1.15]">Distribution</span><div class="dex-tm-dist-row whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${ballPart}${giftExtraRaw ? `<span class="dex-tm-dist-meta"> · ${esc(giftExtraRaw)}</span>` : ''}</div></div>`;
        const stCls = tm.status === 'active' ? ' is-live' : tm.status === 'ended' ? ' is-ended' : ' is-upcoming';
        const stTxt = tm.status === 'active' ? 'LIVE' : tm.status === 'ended' ? 'Ended' : 'Upcoming';
        const stPillHtml = `<span class="dex-tm-status${stCls}">${stTxt}${tm.dateTxt ? ` · ${esc(tm.dateTxt)}` : ''}</span>`;
        const noteHtml = tm.text
          ? `<div class="dex-tm-note bg-slate-50 [border-top:1px_solid_#cbd5e1] py-[3px] px-2 text-[10.5px] leading-[1.3] text-slate-600 whitespace-nowrap overflow-hidden text-ellipsis" title="${esc(tm.text)}">${esc(tm.text)}</div>`
          : '';
        tmLoadoutHtml = `<div class="dex-tm-box is-gift"><div class="dex-tm-bar flex items-center justify-between gap-2 [padding:2px_6px_2px_8px] bg-slate-100 [border-bottom:1px_solid_#cbd5e1] min-w-0"><span class="dex-tm-bar-ttl text-[9px] font-black uppercase tracking-[.06em] text-slate-600 whitespace-nowrap overflow-hidden text-ellipsis min-w-0">🎁 ${esc(tm.title || 'Mystery Gift')}</span>${stPillHtml}</div><div class="dex-tm-loadout">${abChip}${itChip}${distChip}</div>${noteHtml}</div>`;
      } else if (isStatic) {
        const whereChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-slate-500 block mb-0 leading-[1.15]">Location</span><b>${esc(tm.md || tm.tr || 'Unknown')}</b><div class="dex-tm-desc">Lv&nbsp;${tm.lv || '?'} · Level-up moves at encounter</div></div>`;
        const noteHtml = tm.hint
          ? `<div class="dex-tm-note border-t border-border px-3 py-2 text-xs leading-5 whitespace-normal text-foreground"><strong>How to encounter</strong> · ${esc(tm.hint)}</div>`
          : '';
        tmLoadoutHtml = `<div class="dex-tm-box is-static"><div class="dex-tm-bar flex items-center justify-between gap-2 [padding:2px_6px_2px_8px] bg-slate-100 [border-bottom:1px_solid_#cbd5e1] min-w-0"><span class="dex-tm-bar-ttl text-[9px] font-black uppercase tracking-[.06em] text-slate-600 whitespace-nowrap overflow-hidden text-ellipsis min-w-0">⭐ ${esc(tm.title || tm.cat || 'Static Encounter')}</span></div><div class="dex-tm-loadout">${abChip}${itChip}${whereChip}</div>${noteHtml}</div>`;
      } else if (tm.kind === 'trade') {
        const natHint = formatNatureHint(tm.nat, tm.pi, tm.mi);
        const natMod = natHint.boost && natHint.drop ? ` · +${natHint.boost} −${natHint.drop}` : '';
        const natChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-slate-500 block mb-0 leading-[1.15]">Nature &amp; IVs</span><b>${esc(tm.nat || 'Hardy')}</b><div class="dex-tm-desc">IVs ${esc((tm.iv || []).join('/'))}${natMod} · Lv&nbsp;${tm.lv || '?'}</div></div>`;
        const whereTarget = resolveWhereMapTarget(tm.tr || '');
        const whereLabel = esc(tm.tr || 'In-Game Trade');
        const whereBody = whereTarget
          ? `<button type="button" class="where-map-link font-bold text-left" data-where-map="${whereMapAttr(whereTarget)}" title="Open map for ${whereLabel}">${whereLabel}</button>`
          : `<b>${whereLabel}</b>`;
        const whereChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-slate-500 block mb-0 leading-[1.15]">Trade Location</span>${whereBody}<div class="dex-tm-desc">Fixed nature, ability, held item &amp; IV spread</div></div>`;
        tmLoadoutHtml = `<div class="dex-tm-box is-trade"><div class="dex-tm-bar flex items-center justify-between gap-2 [padding:2px_6px_2px_8px] bg-slate-100 [border-bottom:1px_solid_#cbd5e1] min-w-0"><span class="dex-tm-bar-ttl text-[9px] font-black uppercase tracking-[.06em] text-slate-600 whitespace-nowrap overflow-hidden text-ellipsis min-w-0">🤝 ${esc(tm.title || 'In-Game Trade')} · Loadout</span></div><div class="dex-tm-loadout">${abChip}${itChip}${natChip}${whereChip}</div></div>`;
      } else if (tm.kind === 'party') {
        const natChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-slate-500 block mb-0 leading-[1.15]">Nature &amp; Training</span><b>${esc(tm.nat)}</b><div class="dex-tm-desc">${tm.sh ? '✨ Shiny · ' : ''}${evTot}&nbsp;EVs · Lv&nbsp;${tm.lv}</div></div>`;
        const calcBtn =
          tm.partyIdx == null
            ? ''
            : `<span class="dex-tm-bar-acts"><button type="button" class="gm-walk-btn is-sm is-sec" onclick="event.stopPropagation();closeGuideModal();calcLoadPartySlot(${Number(tm.partyIdx)})" title="Load this Pokémon into the Damage Calculator"><svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords"/></svg><span>Load in Calc</span><span class="gm-walk-arr" aria-hidden="true">→</span></button></span>`;
        tmLoadoutHtml = `<div class="dex-tm-box"><div class="dex-tm-bar flex items-center justify-between gap-2 [padding:2px_6px_2px_8px] bg-slate-100 [border-bottom:1px_solid_#cbd5e1] min-w-0"><span class="dex-tm-bar-ttl text-[9px] font-black uppercase tracking-[.06em] text-slate-600 whitespace-nowrap overflow-hidden text-ellipsis min-w-0">🎒 ${esc(tm.tr || 'Team Party')} · Loadout</span>${calcBtn}</div><div class="dex-tm-loadout">${abChip}${itChip}${natChip}</div></div>`;
      } else {
        const natChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-slate-500 block mb-0 leading-[1.15]">Nature &amp; Training</span><b>${esc(tm.nat)}</b><div class="dex-tm-desc">${tm.sh ? '✨ Shiny · ' : ''}${tm.mg ? 'Mega Evolves · ' : ''}${evTot}&nbsp;EVs · Lv&nbsp;${tm.lv}</div></div>`;
        const trRec = tm.tid == null ? null : getTrainers()[String(tm.tid)];
        const trWalkBtn =
          trRec && trRec.a
            ? `<button type="button" class="gm-walk-btn is-sm" onclick="event.stopPropagation();jumpToTrainerInGuide('${esc(trRec.a)}', ${trRec.a.startsWith('zone-') || trRec.a.startsWith('boss-') || trRec.a.startsWith('ch-') ? 'true' : 'false'})" title="Jump to this trainer in the Walkthrough"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Walkthrough</span><span class="gm-walk-arr" aria-hidden="true">→</span></button>`
            : '';
        const tmk = tm._tmk || (tm.tid != null && tm._slot !== '' && tm._slot != null ? `${tm.tid}:${tm._slot}` : '');
        const trCalcBtn = tmk
          ? `<button type="button" class="gm-walk-btn is-sm is-sec" onclick="event.stopPropagation();closeGuideModal();calcLoadTrainerMon('${esc(tmk)}')" title="Load ${esc(tm.n || 'this Pokémon')} into the Damage Calculator"><svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords"/></svg><span>Calc</span><span class="gm-walk-arr" aria-hidden="true">→</span></button>`
          : '';
        const fullTeamBtn = `<button type="button" class="gm-walk-btn is-sm is-sec" data-trainer-link="${tm.tid}" data-card-mode="${esc(tm.cardMode)}" data-tr-hi="${esc(`${tm.tid}:${tm._slot ?? ''}`)}" title="Open trainer dossier &amp; full team"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-user"/></svg><span>Full Team</span><span class="gm-walk-arr" aria-hidden="true">→</span></button>`;
        tmLoadoutHtml = `<div class="dex-tm-box"><div class="dex-tm-bar flex items-center justify-between gap-2 [padding:2px_6px_2px_8px] bg-slate-100 [border-bottom:1px_solid_#cbd5e1] min-w-0"><span class="dex-tm-bar-ttl text-[9px] font-black uppercase tracking-[.06em] text-slate-600 whitespace-nowrap overflow-hidden text-ellipsis min-w-0">⚔ ${esc(tm.tr)} · Loadout</span><span class="dex-tm-bar-acts">${trWalkBtn}${trCalcBtn}${fullTeamBtn}</span></div><div class="dex-tm-loadout">${abChip}${itChip}${natChip}</div></div>`;
      }

      actMoveRows = (tm.mvs || [])
        .map((mid) => {
          const mv = MOVES[mid];
          if (!mv) {
            return '';
          }
          const bp = mv[3] > 1 ? mv[3] : mv[3] === 1 ? 'Var' : ' - ';
          const acc = mv[4] >= 1 && mv[4] <= 100 ? `${mv[4]}%` : ' - ';
          const isStab = mv[2] !== 0 && p.t.includes(mv[1]);
          const stabTag = isStab ? ' <span class="mcb-stab" title="1.5× Same-Type Attack Bonus">STAB</span>' : '';
          return (
            `<tr class="clk-row" data-move-link="${mid}">` +
            `<td><b>${esc(mv[0])}</b>${stabTag}<div class="dex-mv-desc [display:-webkit-box] [-webkit-box-orient:vertical] [-webkit-line-clamp:2] [line-clamp:2] overflow-hidden text-[10.5px] text-slate-600 leading-[1.35] mt-[3px] font-medium min-h-[calc(1.35em_*_2)] max-h-[calc(1.35em_*_2)]">${mv[6] ? esc(mv[6]) : ''}</div></td>` +
            `<td>${tpill(mv[1])}</td><td>${catImg(mv[2])}</td><td><b>${bp}</b></td><td>${acc}</td><td>${mv[5] || ' - '}</td></tr>`
          );
        })
        .join('');
    }

    const _fmtMoveRow = (srcHtml, mid, isNew) => {
      const mv = MOVES[mid];
      if (!mv) {
        return '';
      }
      const bp = mv[3] > 1 ? mv[3] : mv[3] === 1 ? 'Var' : ' - ';
      const acc = mv[4] >= 1 && mv[4] <= 100 ? `${mv[4]}%` : ' - ';
      const pp = mv[5] || ' - ';
      const isStab = mv[2] !== 0 && p.t.includes(mv[1]);
      const stabTag = isStab ? ' <span class="mcb-stab" title="1.5× Same-Type Attack Bonus">STAB</span>' : '';
      const tag = isNew
        ? '&nbsp;<span class="text-amber-700 dark:text-amber-400 font-black" title="New Move">★</span>'
        : '';
      return `<tr class="clk-row ${isNew ? 'ls-new' : ''}" data-move-link="${mid}"><td>${srcHtml}</td><td><b>${esc(mv[0])}</b>${stabTag}${tag}</td><td>${tpill(mv[1])}</td><td>${catImg(mv[2])}</td><td>${bp}</td><td>${acc}</td><td>${pp}</td></tr>`;
    };
    const lsRows = () =>
      p.ls
        .map((x) => {
          const lv = x[0] === 0 ? 'Evo' : x[0] === 1 ? 'Lv&nbsp;1' : 'Lv&nbsp;' + x[0];
          return _fmtMoveRow(`<b>${lv}</b>`, x[1], x[2]);
        })
        .join('');
    const tmEntries = [...p.tm.map((b) => TM_STD[b]).filter(Boolean), ...p.xt.map((b) => TM_EXT[b]).filter(Boolean)];
    const mvCols = window.innerWidth <= 720 ? 6 : 7;
    const tmRows = () =>
      tmEntries.length > 0
        ? tmEntries
            .map((t) =>
              _fmtMoveRow(
                `<span class="dex-tm-code [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace] text-[10.5px] font-black text-blue-700 whitespace-nowrap">${esc(t[0])}</span>`,
                t[3] || 0,
                0,
              ),
            )
            .join('')
        : `<tr><td colspan="${mvCols}" class="dex-mv-empty">No compatible TMs recorded for this form.</td></tr>`;
    const eggList = p.eg || [];
    const eggRows = () =>
      eggList.length > 0
        ? eggList.map((m) => _fmtMoveRow('<span class="dex-egg-src">Egg</span>', m, 0)).join('')
        : `<tr><td colspan="${mvCols}" class="dex-mv-empty">No Egg / DexNav moves recorded for this form.</td></tr>`;

    // ROM-extracted Move Tutors (60 Shard + 9 Special)
    const tutorsDb = getTutorsSync();
    const tutorById = tutorsDb ? new Map(tutorsDb.tutors.map((t) => [t.id, t])) : null;
    const monTutorIds = tutorsDb && tutorsDb.byMon && tutorsDb.byMon[String(p.i)] ? tutorsDb.byMon[String(p.i)] : [];
    const tutorRows = () =>
      monTutorIds.length > 0
        ? monTutorIds
            .map((mid) => {
              const tr = tutorById ? tutorById.get(mid) : null;
              let badge =
                '<span class="dex-tm-code [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace] text-[10.5px] font-black text-blue-700 whitespace-nowrap">Tutor</span>';
              if (tr) {
                if (tr.cost > 0) {
                  const colorFull = `${tr.color[0].toUpperCase()}${tr.color.slice(1)}`;
                  badge = `<span class="tutor-shard-pill is-${esc(tr.color)}" title="${esc(colorFull)} Shard ×${tr.cost}">${esc(colorFull[0])}·${tr.cost}</span>`;
                } else {
                  badge = '<span class="tutor-shard-pill is-special" title="Special Tutor">Special</span>';
                }
              }
              return _fmtMoveRow(badge, mid, 0);
            })
            .join('')
        : `<tr><td colspan="${mvCols}" class="dex-mv-empty">No Move Tutor moves recorded for this form.</td></tr>`;

    // Inline Wild Held Item badges (from ROM a/0/1/6)
    const whDb = getWildHeldSync();
    const wildHeldList = whDb && whDb.byPidx && whDb.byPidx[String(p.i)] ? whDb.byPidx[String(p.i)] : [];
    const wildHeldHtml =
      wildHeldList.length > 0
        ? `<div class="dex-find-sec flex flex-col gap-1.5"><div class="bp-sec-hdr text-[12px] font-black text-slate-900 [margin:12px_0_5px] flex items-center justify-between gap-1.5 flex-wrap"><span>🎒 Wild Held Items (${wildHeldList.length})</span><span class="text-[10px] text-slate-600 dark:text-zinc-300">Compound Eyes boosts 50%→60%, 5%→20%</span></div>` +
          `<div class="gm-chip-wrap">${wildHeldList
            .map(([, inm, ik, pct]) => {
              const ce = pct === 50 ? '60%' : pct === 5 ? '20%' : pct === 1 ? '5%' : '100%';
              const ic = ITEM_ICONS[ik]
                ? `<img src="${ITEM_ICONS[ik]}" width="18" height="18" class="[image-rendering:pixelated]" alt="">`
                : '';
              return `<span class="gm-mon-chip clk-inline" data-item-link="${esc(ik)}" title="Wild drop rate: ${pct}% (With Compound Eyes: ${ce})  -  Click for item details">${ic}<b>${esc(inm)}</b> <span class="wh-pct">${pct}%</span></span>`;
            })
            .join('')}</div></div>`
        : '';
    const wildHeldMini =
      wildHeldList.length > 0
        ? ` · Wild Held: ${wildHeldList
            .map(
              ([, inm, ik, pct]) =>
                `<span class="clk-inline wh-mini-chip" data-item-link="${esc(ik)}" title="Wild drop rate: ${pct}%">${esc(inm)} (${pct}%)</span>`,
            )
            .join(', ')}`
        : '';

    const normUri = MON_IMG[p.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
    const shinyUri = getShinyImg(p.s) || normUri;
    const initUri = initShiny ? shinyUri : normUri;
    const flavor = (form) => {
      const catLeft = form.ct ? `📖 ${esc(form.ct)}` : '📖 Pokédex Entry';
      const catRight = form.dg
        ? `<span class="dex-flavor-sep text-slate-500 [opacity:.55] font-bold">·</span><span class="dex-flavor-src">Pokémon ${esc(form.dg)}</span>`
        : '';
      const catLine = `<div class="dex-flavor-cat flex items-baseline justify-start gap-[5px] flex-wrap text-[10.5px] font-black uppercase tracking-[.05em] text-sky-700 mb-0 leading-[1.25] pr-7"><span>${catLeft}</span>${catRight}</div>`;
      const descLine = form.ds
        ? `<p class="dex-flavor-txt">“${esc(form.ds)}”</p>`
        : '<p class="dex-flavor-txt text-slate-600! dark:text-zinc-300!">No Pokédex entry recorded for this form.</p>';
      return catLine + descLine;
    };
    const abLinks = (p.ab || [])
      .filter((a, idx) => a && a !== '--' && (idx !== 1 || a !== p.ab[0]))
      .map((a, idx) => {
        const ak = a.toLowerCase().replaceAll(/[^a-z0-9]/g, '');
        const isHa = (!p.m && idx === 2) || (!p.m && p.ab[2] === a && a !== p.ab[0] && a !== p.ab[1]);
        return `<span class="clk-inline" data-ab-link="${esc(ak)}" style="font-weight:800;color:${isHa ? '#7c3aed' : '#0f172a'}">${isHa ? 'HA: ' : ''}${esc(a)}</span>`;
      })
      .join(' · ');
    const msLink =
      p.m && p.ms
        ? ` · <span class="whitespace-nowrap">Hold <span class="clk-inline text-amber-700 dark:text-amber-300! font-extrabold!" data-item-link="${esc(p.ms.toLowerCase().replaceAll(/[^a-z0-9]/g, ''))}">${esc(p.ms)}</span></span>`
        : '';
    const hasPreEvo = (EVO_PARENTS[p.i] || []).length > 0 && !p.m;
    const hasEvo = _hasEvoFamily(p.i);
    const hasForms = siblings.length > 1;
    const findCount = p.lc.length + trApps.length;

    const availTabs = [];
    if (hasActMvs) {
      availTabs.push('act');
    }
    availTabs.push('ls', 'tm', 'tutor', 'egg');
    if (hasEvo) {
      availTabs.push('evo');
    }
    if (hasForms) {
      availTabs.push('forms');
    }
    availTabs.push('find');
    const effTab = availTabs.includes(activeTab) ? activeTab : hasActMvs ? 'act' : 'ls';

    const lsFoot = hasPreEvo
      ? '💡 Pokémon Summary Move Relearner: recall level-up moves from earlier evolutionary stages anytime!'
      : '💡 Click any move for full Power, Accuracy, Effect & compatible learners.';
    const isParty = Boolean(tm?.kind === 'party');
    const isTrade = Boolean(tm?.kind === 'trade');
    const footByTab = {
      act: tm?.guideGift
        ? `Gift moves at Lv ${tm.lv}`
        : isGift
          ? `🎁 Lv ${tm?.lv || 1} Mystery Gift moveset  -  click any move for full Power, Accuracy & Effect.`
          : isStatic
            ? `⭐ Lv ${tm?.lv || '?'} encounter moveset (level-up at battle)  -  click any move for full Power, Accuracy & Effect.`
            : isTrade
              ? `🤝 Lv ${tm?.lv || '?'} trade moveset (level-up at receive)  -  click any move for full Power, Accuracy & Effect.`
              : isParty
                ? `🎒 Lv ${tm?.lv || 50} party moveset  -  click any move for full Power, Accuracy & Effect.`
                : `⚔ Lv ${tm?.lv || ''} battle loadout  -  click any move for full Power, Accuracy & Effect.`,
      ls: lsFoot,
      tm: '💿 Compatible TMs & HMs  -  click any move for location, Effect & learners.',
      tutor: '🎓 Shard Tutors (Driftveil Red, Lentimas Blue, Humilau Yellow, Nacrene Green) & Special Tutors.',
      egg: '🥚 Egg & DexNav moves  -  click any move for Power, Accuracy & Effect.',
      evo: '🧬 Click any Pokémon or Evolution Item for full details.',
      forms: `✨ ${siblings.length} forms  -  click any form to preview its stats, typing & moveset.`,
      find: '📍 Click any location to jump to its chapter, or a trainer for their full team.',
    };
    const isRelearnActive = effTab === 'ls' && hasPreEvo;

    const tabBtn = (key, label, countHtml, tip) => {
      const on = key === effTab;
      const reAttr = key === 'ls' && hasPreEvo ? ' data-foot-relearn="1"' : '';
      return `<button type="button" class="dex-mv-tab${on ? ' active' : ''}" role="tab" aria-selected="${on ? 'true' : 'false'}" data-mv-tab="${key}" data-foot-txt="${esc(footByTab[key] || '')}"${reAttr} title="${esc(tip)}" onclick="switchDexMvTab(this,'${key}')">${label}${countHtml}</button>`;
    };
    const tabsHtml =
      (hasActMvs
        ? tabBtn(
            'act',
            tm.guideGift
              ? '🎁 Gift'
              : isGift
                ? '🎁 Event'
                : isStatic
                  ? '⭐ Encounter'
                  : isTrade
                    ? '🤝 Trade'
                    : isParty
                      ? '🎒 Moves'
                      : '⚔ Battle',
            ` <span>${(tm.mvs || []).length}</span>`,
            isGift
              ? 'Mystery Gift Event Moveset'
              : isStatic
                ? 'Static / Gift Encounter Moveset'
                : isTrade
                  ? 'In-Game Trade Moveset'
                  : isParty
                    ? 'Active Party Moveset'
                    : 'Active Trainer Battle Moveset',
          )
        : '') +
      tabBtn('ls', '📖 Level-Up', ` <span>${p.ls.length}</span>`, 'Level-Up Learnset') +
      tabBtn('tm', '💿 TMs', ` <span>${tmEntries.length}</span>`, 'Compatible TMs & HMs') +
      tabBtn('tutor', '🎓 Tutors', ` <span>${monTutorIds.length}</span>`, 'Move Tutor Moves (Shard & Special)') +
      tabBtn('egg', '🥚 Egg', ` <span>${eggList.length}</span>`, 'Egg & DexNav Moves') +
      (hasEvo ? tabBtn('evo', '🧬 Evo', '', 'Evolution Chain & Mega Forms') : '') +
      (hasForms
        ? tabBtn('forms', '✨ Forms', ` <span>${siblings.length}</span>`, 'All Regional, Alternate & Mega Forms')
        : '') +
      tabBtn(
        'find',
        '📍 Find',
        findCount ? ` <span>${findCount}</span>` : '',
        'Wild Locations, Gifts & Trainer Appearances',
      );

    const actPaneHtml = hasActMvs
      ? `<table class="ls-tbl ls-tbl-mvs dex-mv-pane${effTab === 'act' ? ' active' : ''}" data-mv-pane="act"><tbody>${actMoveRows}</tbody></table>`
      : '';
    const actHeadHtml = hasActMvs
      ? `<table class="ls-tbl ls-tbl-mvs ls-head-tbl${effTab === 'act' ? ' active' : ''}" data-mv-head="act"><thead><tr><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th></tr></thead></table>`
      : '';
    const isTblTab = effTab === 'act' || effTab === 'ls' || effTab === 'tm' || effTab === 'tutor' || effTab === 'egg';
    const evoPaneHtml = hasEvo
      ? `<div class="dex-mv-pane dex-evo-pane${effTab === 'evo' ? ' active' : ''}" data-mv-pane="evo">${renderEvoChain(p.i)}</div>`
      : '';
    const formsPaneHtml = hasForms
      ? (() => {
          const baseNm0 = siblings[0].n;
          const cards = siblings
            .map((sf) => {
              const fUri =
                MON_IMG[sf.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
              const isCur = sf.i === p.i;
              const fShort = _shortDexFormLabel(sf.n, baseNm0);
              return (
                `<div class="dex-form-card${isCur ? ' cur' : ''}" title="${esc(sf.n)} · BST ${sf.st[6]}" ${isCur ? '' : `data-dex="${sf.i}"`}>` +
                `<img class="df-spr" src="${fUri}" alt="${esc(sf.n)}">` +
                `<div class="dex-form-card-info min-w-0 flex-1 flex flex-col gap-0.5">` +
                `<div class="dex-form-card-nm">${esc(fShort)}</div>` +
                `<div class="dex-form-card-sub flex items-center gap-[3px] flex-nowrap">${sf.t.map(tpill).join('')}<span class="dex-form-card-bst">${sf.st[6]}</span></div>` +
                `</div></div>`
              );
            })
            .join('');
          return `<div class="dex-mv-pane dex-forms-pane${effTab === 'forms' ? ' active' : ''}" data-mv-pane="forms" data-form-dex="${p.d}"><div class="dex-forms-grid grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[7px] [align-content:start]">${cards}</div></div>`;
        })()
      : '';
    const findPaneHtml =
      `<div class="dex-mv-pane dex-find-pane${effTab === 'find' ? ' active' : ''}" data-mv-pane="find">` +
      `<div class="dex-find-sec flex flex-col gap-1.5"><div class="bp-sec-hdr text-[12px] font-black text-slate-900 [margin:12px_0_5px] flex items-center justify-between gap-1.5 flex-wrap"><span>📍 Where to Find (Wild, Grotto, Gift &amp; Static)${p.lc.length > 0 ? ` (${p.lc.length})` : ''}</span></div>${locHtml}</div>` +
      `${wildHeldHtml}${trAppHtml}</div>`;

    const heroChkHtml =
      p.m || p.nt
        ? ''
        : `<label class="trk-pill-lbl trk-cb-only dex-hero-chk${isTrk(`mon:${p.i}`) ? ' trk-done' : ''}" onclick="event.stopPropagation()" title="Mark as caught" aria-label="Mark as caught"><input type="checkbox" class="trk-cb" data-trk="mon:${p.i}"${isTrk(`mon:${p.i}`) ? ' checked' : ''}></label>`;

    const bodyHtml = `<div class="dex-sheet">
    <div class="dex-entry-bar [grid-column:1_/_-1] relative grid grid-cols-[auto_1fr] gap-3 items-center bg-slate-50 [border:1px_solid_#cbd5e1] rounded-[10px] py-[9px] px-3 shrink-0">
      <button type="button" class="dex-spr-box dex-spr-toggle${initShiny ? ' shiny-box' : ''}" id="dex-hero-spr-btn" data-mon-name="${esc(p.n)}" data-mon-key="${esc(p.s || '')}" data-shiny="${initShiny ? '1' : '0'}" onclick="toggleDexModalShiny(this)" title="Click to toggle Shiny / Normal sprite" aria-pressed="${initShiny ? 'true' : 'false'}">
        <div class="dex-spr-stage w-22 h-20 flex items-center justify-center overflow-hidden shrink-0"><img id="dex-hero-spr-img" fetchpriority="high" src="${initUri}" decoding="sync" alt="${esc(p.n)}${initShiny ? ' Shiny' : ''}"><canvas id="dex-hero-spr-cvs" class="dex-spr-cvs" hidden></canvas></div>
        <span class="dex-spr-lbl inline-flex items-center justify-center gap-[3px] h-4 leading-[16px] text-[9.5px] font-black uppercase tracking-[.05em] text-slate-600 shrink-0" id="dex-hero-spr-lbl">${initShiny ? '✨ Shiny' : 'Normal'}</span>
      </button>
      <div class="dex-entry-main min-w-0 flex flex-col gap-[3px]">
        <div class="dex-hero-meta flex items-center justify-between gap-2.5 flex-nowrap pr-7">
          <div class="dex-hero-lead"><div class="dex-hero-types inline-flex items-center gap-1 shrink-0">${p.t.map(tpill).join('')}</div><div class="dex-hero-abs">${abLinks}${msLink}${wildHeldMini}</div></div>
          ${heroChkHtml}
        </div>
        ${tm ? tmLoadoutHtml : `<div class="dex-flavor-block">${formSlot(forms.map(flavor), 'flex flex-col gap-[3px]')}</div>`}
      </div>
    </div>
    <div class="dex-cols grid grid-cols-[minmax(0,_0.94fr)_minmax(0,_1.18fr)] gap-3.5 items-stretch flex-[1_1_0] min-h-0">
      <div class="dex-col-l">
        <div class="bp-sec-hdr text-[12px] font-black text-slate-900 [margin:12px_0_5px] flex items-center justify-between gap-1.5 flex-wrap"><span>📊 ${isFixedTm ? `Stats at Lv&nbsp;${tm.lv}${tm.lvDelta ? ` (${tm.lvDelta > 0 ? `+${tm.lvDelta} Challenge` : `${tm.lvDelta} Easy`})` : ''} &amp; Base Spread` : isGift ? `Stats at Lv&nbsp;${tm.lv || 1} (Mystery Gift) &amp; Base Spread` : isStatic ? `Stats at Lv&nbsp;${tm.lv || '?'} (Encounter) &amp; Base Spread` : 'Base Stats &amp; Ranges'}</span><span class="text-[11px] text-muted-foreground">BST ${bstStr}</span></div>
        <div class="tbl-scroll">
        <table class="bp-stat-tbl w-full border-separate [border-spacing:0] text-[11px] bg-white [border:1px_solid_#cbd5e1] rounded-[8px] overflow-hidden">
          <thead>${statThead}</thead>
          <tbody>${statRows}<tr class="tot-row"><td>Total</td><td class="num">${bstVal}</td><td colspan="3" class="text-[10px] text-slate-500 font-semibold">${statTotSub}</td></tr></tbody>
        </table>
        </div>
        <div class="bp-sec-hdr text-[12px] font-black text-slate-900 [margin:12px_0_5px] flex items-center justify-between gap-1.5 flex-wrap"><span>🛡 Type Effectiveness (Defensive)</span>${retypePill}</div>
        ${renderTypeDefTable(forms)}
      </div>
      <div class="dex-col-r">
        <div class="dex-mv-bar flex items-center justify-between gap-2 [margin:0_0_6px] flex-nowrap min-w-0 shrink-0">
          <div class="dex-mv-tabs sc-mask-x" role="tablist" aria-label="Pokémon Details Tabs">${tabsHtml}</div>
        </div>
        <div class="dex-r-frame flex-[1_1_0] min-h-0 flex flex-col [border:1px_solid_#e2e8f0] rounded-[8px] bg-slate-50 overflow-hidden">
          <div class="ls-head-bar" id="dex-ls-head"${isTblTab ? '' : ' hidden'}>
            ${actHeadHtml}
            <table class="ls-tbl ls-head-tbl${effTab === 'ls' ? ' active' : ''}" data-mv-head="ls"><thead><tr><th>Lv</th><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th></tr></thead></table>
            <table class="ls-tbl ls-head-tbl${effTab === 'tm' ? ' active' : ''}" data-mv-head="tm"><thead><tr><th>TM</th><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th></tr></thead></table>
            <table class="ls-tbl ls-head-tbl${effTab === 'tutor' ? ' active' : ''}" data-mv-head="tutor"><thead><tr><th>Tutor</th><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th></tr></thead></table>
            <table class="ls-tbl ls-head-tbl${effTab === 'egg' ? ' active' : ''}" data-mv-head="egg"><thead><tr><th>Src</th><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th></tr></thead></table>
          </div>
          <div class="sc-shell sc-shell-flush dex-ls-sc" data-sc-for="ls">
            <div class="ls-wrap dex-ls-wrap sc-mask-y">
              ${actPaneHtml}
              <table class="ls-tbl dex-mv-pane${effTab === 'ls' ? ' active' : ''}" data-mv-pane="ls"><tbody>${effTab === 'ls' ? lsRows() : ''}</tbody></table>
              <table class="ls-tbl dex-mv-pane${effTab === 'tm' ? ' active' : ''}" data-mv-pane="tm"><tbody>${effTab === 'tm' ? tmRows() : ''}</tbody></table>
              <table class="ls-tbl dex-mv-pane${effTab === 'tutor' ? ' active' : ''}" data-mv-pane="tutor"><tbody>${effTab === 'tutor' ? tutorRows() : ''}</tbody></table>
              <table class="ls-tbl dex-mv-pane${effTab === 'egg' ? ' active' : ''}" data-mv-pane="egg"><tbody>${effTab === 'egg' ? eggRows() : ''}</tbody></table>
              ${evoPaneHtml}
              ${formsPaneHtml}
              ${findPaneHtml}
            </div>
          </div>
          <div class="dex-r-foot${isRelearnActive ? ' is-relearn' : ''}">${esc(footByTab[effTab] || '')}</div>
        </div>
      </div>
    </div>
  </div>`;
    const anchor = tm?.kind === 'static' ? staticGuideAnchor(p.lc || [], tm.lv, tm.md, getIdMapSync()) : '';
    const jump = anchor
      ? `<div class="gm-modal-foot"><div class="gm-foot-acts inline-flex items-center ml-auto"><button type="button" class="gm-walk-btn" data-guide-jump="${esc(anchor)}"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Jump to encounter</span><span class="gm-walk-arr" aria-hidden="true">→</span></button></div></div>`
      : '';
    return {
      body: bodyHtml,
      foot: infoboxHtml + jump,
      activeTab: effTab,
      renderRows: { ls: lsRows, tm: tmRows, tutor: tutorRows, egg: eggRows },
    };
  }

  // =========================================================================
  // Unified Interactive Guide Modal (Pokédex + Trainer Instance + Items + Moves + Abilities)
  // =========================================================================
  const gmHistory = [];
  const _MOVE_LEARNERS_CACHE = {};
  const _AB_BEARERS_CACHE = {};
  let _gmScrollToken = 0;

  function _resetModalScroll(gm, gmBody, targetTop) {
    const y = typeof targetTop === 'number' && targetTop > 0 ? targetTop : 0;
    const gmMain = document.querySelector('#gm-main');
    if (gm) {
      gm.scrollTop = 0;
    }
    if (gmMain) {
      const mainScrolls = gmMain.scrollHeight > gmMain.clientHeight + 1;
      gmMain.scrollTop = mainScrolls ? y : 0;
    }
    if (gmBody) {
      const trmScroll = gmBody.querySelector('.trm-team-scroll');
      if (trmScroll && trmScroll.scrollHeight > trmScroll.clientHeight + 1) {
        trmScroll.scrollTop = y;
        gmBody.scrollTop = 0;
      } else {
        const bodyScrolls = gmBody.scrollHeight > gmBody.clientHeight + 1;
        gmBody.scrollTop = bodyScrolls ? y : 0;
      }
      if (y === 0) {
        gmBody.querySelectorAll('.ls-wrap, .gm-chip-wrap, .tm-bag, .trm-team-scroll').forEach((el) => {
          el.scrollTop = 0;
        });
      }
    }
  }

  let _dexActiveTab = 'ls';

  // A later click supersedes an earlier data wait. The shared cache fills
  // Continue for other consumers, but cannot reopen a dismissed dialog.
  let pendingModal = null;
  function cancelPendingModal() {
    if (!pendingModal) {
      return;
    }
    Effect.runFork(Fiber.interrupt(pendingModal));
    pendingModal = null;
  }

  // Search owns only the request it started. A later selection may replace it.
  /** @param {() => void} settled */
  function observePendingModal(settled) {
    const request = pendingModal;
    if (!request) {
      settled();
      return;
    }
    const unsubscribe = request.addObserver(settled);
    return () => {
      unsubscribe();
      if (pendingModal === request) cancelPendingModal();
    };
  }

  /** @param {() => void} open */
  function prepareModal(
    open,
    { indexOnly = false, trainers = false, sprites = false, extras = false, anchors = false } = {},
  ) {
    cancelPendingModal();
    const jobs = [loadCore, indexOnly ? loadDexIndex : loadDex];
    if (anchors) jobs.push(optional(ensureIdMapLoaded));
    if (trainers) {
      jobs.push(loadTrMons);
    }
    if (sprites) {
      jobs.push(Effect.ignore(loadSpritePack));
    }
    if (extras) {
      jobs.push(Effect.ignore(loadTutors), Effect.ignore(loadWildHeld));
    }
    pendingModal = Effect.runFork(
      Effect.all(jobs, parallel).pipe(
        Effect.match({
          onFailure: (error) => {
            pendingModal = null;
            showGuideToast(error.message, 'err');
          },
          onSuccess: () => {
            pendingModal = null;
            open();
          },
        }),
      ),
    );
  }

  // Lay out one likely encounter while the pointer rests on it. The closed
  // dialog stays hidden and unfocusable. Reuse only a matching ordinary
  // encounter with unchanged tracker state, language and viewport.
  let preparedEncounter;
  let encounterTimer;
  function discardEncounter() {
    clearTimeout(encounterTimer);
    encounterTimer = undefined;
    if (!preparedEncounter) return;
    const { dialog } = preparedEncounter;
    preparedEncounter = undefined;
    delete dialog.dataset.preparing;
    if (!dialog.open) {
      dialog.querySelector('#gm-body').replaceChildren();
      dialog.querySelector('#gm-foot').replaceChildren();
      dialog.querySelector('#gm-foot').classList.remove('has-foot');
    }
  }

  function prepareEncounter(chip) {
    if (preparedEncounter?.chip === chip) return;
    discardEncounter();
    const dialog = document.getElementById('guide-modal');
    if (!dialog || dialog.open) return;
    const id = chip.dataset.dex;
    const current = () =>
      encounterTimer === timer &&
      !dialog.open &&
      chip.isConnected &&
      chip.matches(':hover, :focus-within') &&
      chip.dataset.dex === id &&
      !_isFastScrolling &&
      appState.view === 'guide';
    const timer = setTimeout(async () => {
      if (!current()) return;
      try {
        await Promise.all([ensureCoreLoaded(), ensureDexLoaded(), ensureTutorsLoaded(), ensureWildHeldLoaded()]);
      } catch {
        return;
      }
      if (!current() || !DEX_BY_I[id]) return;
      const sheet = renderDexSheet(DEX_BY_I[id], null, 'ls');
      const { body, foot } = sheet;
      dialog.dataset.mtype = 'dex';
      dialog.querySelector('#gm-body').innerHTML = replaceUiEmojis(body);
      const footer = dialog.querySelector('#gm-foot');
      footer.innerHTML = replaceUiEmojis(foot || '');
      footer.classList.toggle('has-foot', Boolean(foot));
      dialog.dataset.preparing = '';
      // Size the move list and bind its scroll edges once, while hidden.
      balanceDexSheetCols();
      preparedEncounter = {
        dialog,
        chip,
        body,
        foot,
        sheet,
        id: Number(id),
        caught: isTrk('mon:' + id),
        lang: document.documentElement.lang,
        width: innerWidth,
        height: innerHeight,
      };
      encounterTimer = setTimeout(discardEncounter, 3000);
    }, 100);
    encounterTimer = timer;
  }

  let releaseGuideFocus;
  function _showGuideModal(kicker, title, bodyHtml, pushEntry, mtype, restoreScroll, navHtml, footHtml) {
    cancelPendingModal();
    const gm = document.querySelector('#guide-modal');
    const gmNav = document.querySelector('#gm-nav');
    const gmMain = document.querySelector('#gm-main');
    const gmBody = document.querySelector('#gm-body');
    const gmFoot = document.querySelector('#gm-foot');
    const wasOpen = isModalOpen(gm);
    const reuse =
      preparedEncounter &&
      preparedEncounter.width === innerWidth &&
      preparedEncounter.height === innerHeight &&
      preparedEncounter.body === bodyHtml &&
      preparedEncounter.foot === footHtml;
    if (reuse) {
      preparedEncounter = undefined;
    }
    discardEncounter();
    // Capture Forms/Evo pane scroll BEFORE swapping DOM so clicking forms or evos NEVER resets scroll!
    const prevFPane = gmBody ? gmBody.querySelector('.dex-forms-pane.active') : null;
    const prevFDex = prevFPane ? prevFPane.dataset.formDex || '' : '';
    const formTop = prevFDex ? Math.max(gmBody.scrollTop, gmMain?.scrollTop || 0) : 0;
    const statsTop = prevFDex ? gmBody.querySelector('.dex-col-l')?.scrollTop || 0 : 0;
    const prevEPane = gmBody ? gmBody.querySelector('.dex-evo-pane.active') : null;
    const prevLsw = prevFPane || prevEPane ? gmBody.querySelector('.dex-ls-wrap') : null;
    const prevPaneScrollY = prevLsw ? prevLsw.scrollTop : 0;
    const prevPaneScrollX = prevLsw ? prevLsw.scrollLeft : 0;
    // Save current modal scroll position before pushing a deeper view (so ← Back can logically restore it)
    if (pushEntry && wasOpen && gmHistory.length > 0 && restoreScroll == null && (gmBody || gmMain)) {
      const trmScroll = gmBody ? gmBody.querySelector('.trm-team-scroll') : null;
      gmHistory.at(-1).st = Math.max(
        trmScroll ? trmScroll.scrollTop || 0 : 0,
        gmBody ? gmBody.scrollTop || 0 : 0,
        gmMain ? gmMain.scrollTop || 0 : 0,
      );
    }
    if (pushEntry) {
      gmHistory.push(pushEntry);
    }
    document.querySelector('#gm-kicker').textContent = kicker;
    document.querySelector('#gm-title').textContent = title;
    if (gmNav) {
      const nh = replaceUiEmojis(navHtml || '');
      gmNav.innerHTML = nh;
      gmNav.classList.toggle('has-nav', Boolean(nh));
    }
    if (gmBody && !reuse) {
      gmBody.innerHTML = replaceUiEmojis(bodyHtml || '');
    }
    if (gmFoot && !reuse) {
      const fh = replaceUiEmojis(footHtml || '');
      gmFoot.innerHTML = fh;
      gmFoot.classList.toggle('has-foot', Boolean(fh));
    }
    document.querySelector('#gm-back').style.display = gmHistory.length > 1 ? 'inline-flex' : 'none';
    const sameForms = prevFDex && gmBody?.querySelector('.dex-forms-pane.active')?.dataset.formDex === prevFDex;
    const targetTop = restoreScroll ?? (sameForms ? formTop : 0);
    if (gm) {
      gm.dataset.mtype = mtype || pushEntry?.t || 'tracker';
      if (!wasOpen) {
        gm.classList.add('is-open');
        if (gm instanceof HTMLDialogElement) releaseGuideFocus = showGuideDialog(gm);
        if (reuse) delete gm.dataset.preparing;
        lockBodyScroll();
      }
      presentDialog(gm);
      const sh = gm.querySelector('.gm-shell');
      if (sh) {
        sh.style.height = '';
        sh.scrollTop = 0;
        const mt = gm.dataset.mtype;
        if ((mt === 'move' || mt === 'item' || mt === 'ab' || mt === 'tracker') && gm.querySelector('.gm-seg-bar')) {
          const h = sh.offsetHeight;
          if (h > 120) {
            sh.style.height = h + 'px';
          }
        }
      }
    }
    const _restorePaneScroll = () => {
      if (!gmBody) {
        return;
      }
      const newLsw = gmBody.querySelector('.dex-ls-wrap');
      if (!newLsw) {
        return;
      }
      const newEP = gmBody.querySelector('.dex-evo-pane.active');
      if (sameForms) {
        const stats = gmBody.querySelector('.dex-col-l');
        if (stats) stats.scrollTop = statsTop;
        newLsw.scrollTop = prevPaneScrollY;
        _updateOneScrollEdge(newLsw);
      } else if (newEP && prevEPane) {
        newLsw.scrollTop = prevPaneScrollY;
        newLsw.scrollLeft = prevPaneScrollX;
        _updateOneScrollEdge(newLsw);
      }
    };
    if (reuse && !targetTop) {
      // The prepared body is new. Only persistent containers can retain a
      // previous offset. The closed dialog has no active pane to restore.
      _gmScrollToken++;
      gmMain.scrollTop = 0;
      gmBody.scrollTop = 0;
      return true;
    }
    // Reset scroll AFTER opening so live scrollbox resets reliably across Chrome, Safari & iOS
    _resetModalScroll(gm, gmBody, targetTop);
    // Sync scroll shadows synchronously BEFORE first paint (no fade-in on initial open or form switch!)
    if (gmBody && mtype !== 'dex') {
      syncScrollEdgeFades(gmBody);
    }
    _restorePaneScroll();
    const stTok = ++_gmScrollToken;
    requestAnimationFrame(() => {
      if (stTok !== _gmScrollToken) {
        return;
      }
      _resetModalScroll(gm, gmBody, targetTop);
      _restorePaneScroll();
      if (gmBody) {
        syncScrollEdgeFades(gmBody);
      }
    });
  }
  function closeGuideModal(opts = {}) {
    cancelPendingModal();
    discardEncounter();
    _stopDexRomAnim();
    _trmLockedShellH = 0;
    const gm = document.querySelector('#guide-modal');
    const gmNav = document.querySelector('#gm-nav');
    const gmBody = document.querySelector('#gm-body');
    const gmFoot = document.querySelector('#gm-foot');
    const finishGuideClose = () => {
      if (gm && isModalOpen(gm)) {
        // Hide CSS shell before leaving the top layer  -  Esc can clear [open]/::backdrop
        // while .is-open alone keeps the modal painted.
        gm.classList.remove('is-open');
        if (gm instanceof HTMLDialogElement) {
          gm.close();
          releaseGuideFocus?.();
          releaseGuideFocus = undefined;
        }
        const sh = gm.querySelector('.gm-shell');
        if (sh) {
          sh.style.height = '';
        }
        unlockBodyScroll();
      }
      gmHistory.length = 0;
      _dexActiveTab = 'ls';
      if (gmNav) {
        gmNav.innerHTML = '';
        gmNav.classList.remove('has-nav');
      }
      if (gmBody) {
        gmBody.innerHTML = '';
      }
      if (gmFoot) {
        gmFoot.innerHTML = '';
        gmFoot.classList.remove('has-foot');
      }
    };
    if (gm) dismissDialog(gm, finishGuideClose, !isModalOpen(gm) || opts.animate === false);
  }
  // Backdrop click + Esc dismissal for both fixed overlay modals
  ['atlas-modal', 'guide-modal'].forEach((id) => {
    const dlg = document.querySelector(`#${id}`);
    if (!dlg) {
      return;
    }
    dlg.addEventListener('cancel', (event) => {
      event.preventDefault();
      if (id === 'atlas-modal') closeAtlasZoom();
      else closeGuideModal();
    });
    dlg.addEventListener('close', () => {
      // Safety net if the dialog left the top layer without our CSS teardown.
      if (dlg.open || !dlg.classList.contains('is-open')) {
        return;
      }
      if (id === 'atlas-modal') {
        closeAtlasZoom({ animate: false });
      } else {
        closeGuideModal({ animate: false });
      }
    });
    dlg.addEventListener('click', (e) => {
      if (e.target !== dlg) {
        return;
      }
      if (id === 'atlas-modal') {
        closeAtlasZoom();
      } else {
        closeGuideModal();
      }
    });
  });
  function guideModalBack() {
    if (gmHistory.length <= 1) {
      return;
    }
    gmHistory.pop();
    const prev = gmHistory.pop();
    const st = typeof prev.st === 'number' ? prev.st : 0;
    if (prev.t === 'static') {
      openStaticFromAtlasPin(prev.zid, prev.pinIdx);
    } else if (prev.t === 'dex') {
      openDexModal(prev.i, prev.tr, st, prev.cm || null, false, prev.cardMode, prev.shiny);
    } else if (prev.t === 'tr') {
      openTrainerModal(prev.tid, prev.hi || '', st, false, prev.cardMode);
    } else if (prev.t === 'item') {
      openItemModal(prev.k, st);
    } else if (prev.t === 'move') {
      openMoveModal(prev.m, st);
    } else if (prev.t === 'ab') {
      openAbilityModal(prev.k, st);
    }
  }

  function scrollFormBar(btn, dir) {
    const bar = btn?.closest('.dex-form-bar');
    const trk = bar?.querySelector('.dex-form-track');
    if (!trk) {
      return;
    }
    const step = Math.max(160, Math.round(trk.clientWidth * 0.65));
    trk.scrollBy({ left: dir * step, behavior: scrollBehavior() });
  }

  function _updateOneScrollEdge(el) {
    if (!el) {
      return;
    }
    const tol = 2;
    const cs = getComputedStyle(el);
    const canY = cs.overflowY === 'auto' || cs.overflowY === 'scroll';
    const canX = cs.overflowX === 'auto' || cs.overflowX === 'scroll';
    const hasT = canY && el.scrollTop > tol;
    const hasB = canY && el.scrollHeight - el.clientHeight - el.scrollTop > tol;
    const hasL = canX && el.scrollLeft > tol;
    const hasR = canX && el.scrollWidth - el.clientWidth - el.scrollLeft > tol;
    const setF = (node, k, on) => {
      if (!node) {
        return;
      }
      if (on) {
        node.setAttribute(k, '1');
      } else {
        node.removeAttribute(k);
      }
    };
    const shell = el.parentElement?.classList.contains('sc-shell') ? el.parentElement : null;
    if (el.classList.contains('dex-form-track')) {
      const bar = el.closest('.dex-form-bar');
      if (bar) {
        const ov = el.scrollWidth > el.clientWidth + 3;
        bar.classList.toggle('is-overflow', ov);
        const bL = bar.querySelector('.dex-form-nav[data-fdir="-1"]');
        const bR = bar.querySelector('.dex-form-nav[data-fdir="1"]');
        if (bL) {
          bL.disabled = !hasL;
        }
        if (bR) {
          bR.disabled = !hasR;
        }
      }
    }
    if (shell) {
      shell.style.removeProperty('--sc-top');
      shell.classList.remove('has-thead');
      el.classList.remove('has-thead');
    }
    setF(el, 'data-sf-t', hasT);
    setF(el, 'data-sf-b', hasB);
    setF(el, 'data-sf-l', hasL);
    setF(el, 'data-sf-r', hasR);
    if (shell) {
      setF(shell, 'data-sf-t', hasT);
      setF(shell, 'data-sf-b', hasB);
      setF(shell, 'data-sf-l', hasL);
      setF(shell, 'data-sf-r', hasR);
    }
  }

  // Keep navigation local to the rail. scrollIntoView can move the entire dialog.
  function revealDexTab(tab) {
    const rail = tab?.parentElement;
    if (!rail || rail.scrollWidth <= rail.clientWidth) return;
    const bounds = rail.getBoundingClientRect();
    const item = tab.getBoundingClientRect();
    const offset =
      item.left < bounds.left + 16 ? item.left - bounds.left - 16 : Math.max(0, item.right - bounds.right + 16);
    if (offset) rail.scrollLeft += offset;
  }

  function syncScrollEdgeFades(root) {
    const scope = root || document;
    const sel =
      '.evo-scroll, .dex-form-track, .dex-mv-tabs, .gm-list-scroll, .trm-team-scroll, .ls-wrap, .gp-ls-wrap, .gm-loc-list, .gm-tr-list, .tm-bag, .rt-grid, .tbl-scroll, .tc-wrap, .pano-track, .atlas-key:not(.rs-body .atlas-key), .journey-bar, .dex-chip-rail, .pf-subtabs, .uc-subtabs';
    scope.querySelectorAll(sel).forEach((el) => {
      if (!el.parentElement?.classList.contains('sc-shell')) {
        if (!el.classList.contains('sc-mask-x') && !el.classList.contains('sc-mask-y')) {
          el.classList.add('sc-self');
        }
      }
      if (!el.dataset.sfBound) {
        el.dataset.sfBound = '1';
        if (el.classList.contains('dex-mv-tabs')) {
          revealDexTab(el.querySelector('.active'));
          el.addEventListener('focusin', (event) => revealDexTab(event.target));
        }
        el.addEventListener(
          'scroll',
          () => {
            const sh = el.parentElement?.classList.contains('sc-shell') ? el.parentElement : null;
            if (sh) {
              sh.classList.add('sf-anim');
            }
            _updateOneScrollEdge(el);
          },
          { passive: true },
        );
        if (
          el.classList.contains('dex-form-track') ||
          el.classList.contains('dex-chip-rail') ||
          el.classList.contains('evo-scroll') ||
          el.classList.contains('dex-mv-tabs')
        ) {
          el.addEventListener(
            'wheel',
            (ev) => {
              if (Math.abs(ev.deltaY) > Math.abs(ev.deltaX) && el.scrollWidth > el.clientWidth + 2) {
                el.scrollLeft += ev.deltaY;
                ev.preventDefault();
              }
            },
            { passive: false },
          );
        } else if (el.classList.contains('dex-ls-wrap')) {
          el.addEventListener(
            'wheel',
            (ev) => {
              if (
                Math.abs(ev.deltaY) > Math.abs(ev.deltaX) &&
                el.scrollHeight <= el.clientHeight + 2 &&
                el.scrollWidth > el.clientWidth + 2
              ) {
                el.scrollLeft += ev.deltaY;
                ev.preventDefault();
              }
            },
            { passive: false },
          );
        }
      }
      _updateOneScrollEdge(el);
    });
  }

  // Bind deferred rows to the sheet that owns them. Back navigation and form
  // switches replace the sheet, so an old renderer can never fill a new one.
  const deferredRows = new WeakMap();
  function switchDexMvTab(btn, tab) {
    const colR = btn?.closest('.dex-col-r');
    if (!colR) {
      return;
    }
    revealDexTab(btn);
    _dexActiveTab = tab;
    colR.querySelectorAll('.dex-mv-tab').forEach((b) => {
      const on = b === btn;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    colR.querySelectorAll('.dex-mv-pane').forEach((p) => {
      if (p.dataset.mvPane === tab && deferredRows.has(p)) {
        p.tBodies[0].innerHTML = replaceUiEmojis(deferredRows.get(p)());
        deferredRows.delete(p);
      }
      p.classList.toggle('active', p.dataset.mvPane === tab);
    });
    const headBar = colR.querySelector('.ls-head-bar');
    if (headBar) {
      const isTbl = tab === 'act' || tab === 'ls' || tab === 'tm' || tab === 'tutor' || tab === 'egg';
      headBar.hidden = !isTbl;
      headBar.querySelectorAll('[data-mv-head]').forEach((h) => {
        h.classList.toggle('active', h.dataset.mvHead === tab);
      });
    }
    const foot = colR.querySelector('.dex-r-foot');
    if (foot) {
      foot.innerHTML = replaceUiEmojis(esc(btn.dataset.footTxt || ''));
      foot.classList.toggle('is-relearn', btn.dataset.footRelearn === '1');
    }
    const lsEl = colR.querySelector('.dex-ls-wrap');
    if (lsEl) {
      const sh = lsEl.parentElement?.classList.contains('sc-shell') ? lsEl.parentElement : null;
      if (sh) {
        sh.classList.remove('sf-anim');
      }
      lsEl.scrollTop = 0;
      lsEl.scrollLeft = 0;
      balanceDexSheetCols();
    }
  }

  function balanceDexSheetCols() {
    const sheet = document.querySelector('#gm-body .dex-sheet');
    if (!sheet) {
      return;
    }
    const colR = sheet.querySelector('.dex-col-r');
    const lsEl = colR && colR.querySelector('.dex-ls-wrap');
    if (lsEl) {
      // Sync every move table's empty-state colspan with the exact visible column count (6 on mobile when PP is hidden, 7 on desktop)
      const headBar = colR && colR.querySelector('.ls-head-bar');
      const _visCols = (tbl) => {
        const paneKey = tbl?.dataset?.mvPane;
        const headTbl = headBar && paneKey ? headBar.querySelector(`[data-mv-head="${paneKey}"]`) : null;
        const row = headTbl?.tHead?.rows[0] || tbl?.tHead?.rows[0];
        if (!row) {
          return paneKey === 'act' ? (window.innerWidth <= 720 ? 5 : 6) : window.innerWidth <= 720 ? 6 : 7;
        }
        const vis = [...row.cells].filter((c) => getComputedStyle(c).display !== 'none').length;
        return vis || row.cells.length || 7;
      };
      lsEl.querySelectorAll('table.dex-mv-pane').forEach((tbl) => {
        const emptyCell = tbl.querySelector('td.dex-mv-empty');
        if (emptyCell) {
          emptyCell.colSpan = _visCols(tbl);
        }
      });
      // Pad any short active move table with empty row slots so the table fills 100% of the fixed right-column height
      const wrapH = lsEl.clientHeight || 0;
      if (wrapH > 80) {
        const actTbl = lsEl.querySelector('table.dex-mv-pane.active');
        if (actTbl) {
          const tb = actTbl.tBodies?.[0];
          if (tb) {
            tb.querySelectorAll('tr.ls-pad-row').forEach((r) => r.remove());
            const realRows = [...tb.rows];
            const hasEmptyMsg = realRows.length === 1 && realRows[0].querySelector('.dex-mv-empty');
            if (realRows.length > 0 && !hasEmptyMsg) {
              const colSpan = _visCols(actTbl);
              const usedH = tb.offsetHeight || 0;
              const remH = wrapH - usedH;
              // One invisible filler absorbs leftover height  -  no stubby fake rows
              if (remH >= 8) {
                tb.insertAdjacentHTML(
                  'beforeend',
                  `<tr class="ls-pad-row is-slot-fill" aria-hidden="true"><td colspan="${colSpan}" style="height:${Math.floor(remH)}px"></td></tr>`,
                );
              }
            }
          }
        }
      }
      _updateOneScrollEdge(lsEl);
    }
    syncScrollEdgeFades(sheet);
  }
  window.addEventListener('resize', () => {
    const gm = document.querySelector('#guide-modal');
    if (isModalOpen(gm)) {
      balanceDexSheetCols();
    }
    syncScrollEdgeFades(document);
  });
  syncScrollEdgeFades(document);
  requestAnimationFrame(() => {
    syncScrollEdgeFades(document);
  });

  function jumpToGuideAnchor(anchorId) {
    if (!anchorId) {
      return;
    }
    closeGuideModal({ animate: false });
    if (typeof window.closeWorldMapModal === 'function') {
      try {
        window.closeWorldMapModal();
      } catch {}
    }
    const curView = document.documentElement.dataset.view || 'guide';
    const targetView = typeof viewForAnchor === 'function' ? viewForAnchor(anchorId) : 'guide';
    if (targetView !== curView) {
      setGuideView(targetView, anchorId === 'vol-ref' || anchorId === 'view-ref' ? '' : anchorId);
      return;
    }
    const isBlock =
      anchorId.startsWith('zone-') ||
      anchorId.startsWith('ch-') ||
      anchorId.startsWith('app-') ||
      anchorId.startsWith('boss-') ||
      anchorId.startsWith('enc-card-') ||
      anchorId.startsWith('static-') ||
      anchorId.startsWith('gift-') ||
      anchorId === 'vol-ref';
    scrollToAnchor(anchorId, {
      behavior: scrollBehavior(),
      centerIfSmall: !isBlock,
      flashClass: 'warp-jump-hi',
      updateHash: true,
    });
  }

  function _ensureTargetVisibleInRef(targetId) {
    const clean = String(targetId || '').replace(/^#/, '');
    if (!clean) {
      return;
    }
    const el = document.querySelector(`#${clean}`);
    if (clean.startsWith('mart-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const q = document.querySelector('#mart-q');
        if (q) {
          q.value = '';
        }
        const allBtn = document.querySelector('#app-econ [data-mcat="all"]');
        if (allBtn) {
          setMartCat(allBtn, 'all');
        } else {
          MART_CAT = 'all';
          filterMarts();
        }
      }
    } else if (clean.startsWith('leg-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const q = document.querySelector('#leg-q');
        if (q) {
          q.value = '';
        }
        const allBtn = document.querySelector('#app-legends [data-lcat="all"]');
        if (allBtn) {
          setLegendCat(allBtn, 'all');
        } else {
          LEG_CAT = 'all';
          filterLegends();
        }
      }
    } else if (clean.startsWith('trade-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const q = document.querySelector('#tr-q');
        if (q) {
          q.value = '';
        }
        const allBtn = document.querySelector('#app-trades [data-tcat="all"]');
        if (allBtn) {
          setTradeCat(allBtn, 'all');
        } else {
          TR_CAT = 'all';
          filterTrades();
        }
      }
    } else if (clean.startsWith('ki-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const q = document.querySelector('#ki-q');
        if (q) {
          q.value = '';
        }
        const allBtn = document.querySelector('#app-megastones [data-kcat="all"]');
        if (allBtn) {
          setKeyItemCat(allBtn, 'all');
        } else {
          KI_CAT = 'all';
          filterKeyItems();
        }
      }
    } else if (clean.startsWith('tm-') || clean.startsWith('hm-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const inp = document.querySelector('#app-tms .filter-bar input');
        if (inp?.value) {
          inp.value = '';
          filterTable(inp, 'tm-tbl');
        }
      }
    } else if (clean.startsWith('mv-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const q = document.querySelector('#mv-q');
        if (q) {
          q.value = '';
        }
        const allBtn = document.querySelector('#app-moves [data-mvcat="all"]');
        if (allBtn) {
          setMoveCat(allBtn, 'all');
        } else {
          MV_CAT = 'all';
          filterMoves();
        }
      }
    } else if (clean.startsWith('wh-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const inp = document.querySelector('#app-wild-held .rp-search');
        if (inp?.value) {
          inp.value = '';
          window.filterWildHeld('');
        }
      }
    }
  }

  let _MAP_TITLE_IDX = null;
  function _resolveItemSourceAnchor(srcText, itemKey, fullTip) {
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
      const mapPairs = [];
      const seenFull = new Set();
      const seenBase = new Set();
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
        const base = full.split(/\s*[ - –(]/)[0].trim();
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
    const _wordBoundPrefix = (a, b) =>
      a === b || a.startsWith(`${b} `) || a.startsWith(`${b}(`) || a.startsWith(`${b} - `) || a.startsWith(`${b},`);
    const _wordBoundIn = (hay, needle) => {
      let idx = hay.indexOf(needle);
      while (idx !== -1) {
        const before = idx === 0 ? ' ' : hay[idx - 1];
        const after = idx + needle.length >= hay.length ? ' ' : hay[idx + needle.length];
        if (!/[a-z0-9]/.test(before) && !/[a-z0-9]/.test(after)) {
          return true;
        }
        idx = hay.indexOf(needle, idx + 1);
      }
      return false;
    };
    // Pass 1: exact match on full cleaned map title (preserves sub-maps like "(Inner)", "(B1F)", " -  Summit Trail")
    if (fullClean.length >= 4) {
      for (const [ttl, anc] of _MAP_TITLE_IDX) {
        if (ttl === fullClean) {
          return anc;
        }
      }
    }
    const prefix = fullClean
      .split(/[ - –·([]/)[0]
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
      return 'boss-' + bossM[1];
    }
    const chM = /\bCh\.?\s*(\d{1,2})\b/i.exec(s);
    if (chM) {
      return 'ch-' + chM[1];
    }
    const spM = /\bSplit\s*(\d{1,2})\b/i.exec(s);
    if (spM) {
      const sn = Number(spM[1]);
      if (sn >= 1 && sn <= 9) {
        return 'ch-' + sn;
      }
      if (sn >= 10) {
        return 'ch-10';
      }
    }
    if (/PokéMart|Mart|Dept\.?\s*Store|Market/i.test(s)) {
      return resolveMartAnchor(s, tip, itemKey) || 'app-econ';
    }
    if (/Mega Stone|^[💎🔮🗝👗🧬⚔💊]/u.test(s)) {
      return itemKey ? 'ki-' + itemKey : 'app-megastones';
    }
    return '';
  }

  function jumpToTrainerInGuide(anchorId, isZone) {
    closeGuideModal({ animate: false });
    if (!anchorId) {
      return;
    }
    scrollToAnchor(anchorId, {
      behavior: scrollBehavior(),
      centerIfSmall: !isZone,
      flashClass: isZone ? 'warp-jump-hi' : 'tr-jump-hi',
      updateHash: true,
    });
  }

  let _trmLockedShellH = 0;

  function switchTrainerModalDiff(mode) {
    const d = mode === 'easy' || mode === 'challenge' ? mode : 'normal';
    const cur = gmHistory.at(-1);
    if (cur?.t !== 'tr') {
      setDifficulty(d);
      return;
    }
    const gm = document.querySelector('#guide-modal');
    const sh = gm ? gm.querySelector('.gm-shell') : null;
    if (sh) {
      const curH = sh.offsetHeight;
      if (curH > 120) {
        _trmLockedShellH = Math.max(_trmLockedShellH, curH);
      }
    }
    const gmBody = document.querySelector('#gm-body');
    const trmScroll = gmBody ? gmBody.querySelector('.trm-team-scroll') : null;
    const st = Math.max(trmScroll ? trmScroll.scrollTop || 0 : 0, gmBody ? gmBody.scrollTop || 0 : 0);
    setDifficulty(d);
    const nextTid = resolveDifficultyTid(cur.tid, d, getTrainers());
    gmHistory.pop();
    openTrainerModal(nextTid, cur.hi || '', st, true);
  }

  function upgradeEncounterMoves(root) {
    const { cards, moves } = encounterIndex;
    for (const hero of root.querySelectorAll('.gp-hero[data-dex], .trc-recv[data-dex], .tr-get[data-dex]')) {
      const level = Number(
        hero.dataset.tradeLv || /\d+/u.exec(hero.querySelector('.gp-lv-pill')?.textContent || '')?.[0],
      );
      if (!level) continue;
      const host = hero.closest('.trc-swap, .tr-swap') || hero;
      if (host.nextElementSibling?.classList.contains('encounter-moves')) continue;
      const page = hero.closest('.gift-page');
      const trade = !page || page.classList.contains('is-trade');
      const kind = trade ? 'trade' : page.classList.contains('is-static') ? 'static' : 'gift';
      enableKeyboardAction(hero);
      hero.dataset.encounterLevel = String(level);
      hero.dataset.encounterKind = kind;
      const card = cards[`${hero.dataset.dex}:${level}`];
      if (!card?.ids.length) continue;
      const rows = card.ids.map((id) => renderBattleMove(id, moves[id], card.types)).join('');
      const label = kind === 'static' ? 'Encounter moves' : kind === 'trade' ? 'Trade moves' : 'Gift moves';
      host.insertAdjacentHTML(
        'afterend',
        `<div class="encounter-moves mb-3 min-w-0 overflow-hidden rounded-lg border border-solid border-border bg-card"><div class="flex items-center justify-between gap-2 border-b border-border bg-muted/50 px-2.5 py-1.5 text-xs font-bold text-foreground"><span>${label} · Lv ${level}</span><span class="flex gap-3 text-[10px] text-muted-foreground"><span>Power</span><span>Acc.</span></span></div>${rows}</div>`,
      );
    }
  }

  /** @param {Readonly<{id:number;level:number}>} choice - Encounter at the selected level.
   * @param {string} zone - Location name.
   * @param {string} marker - Map reference.
   * @returns {string} Team card markup.
   */
  function renderStaticCard({ id, level }, zone, marker) {
    const p = DEX_BY_I[id];
    const tm = {
      kind: 'static',
      lv: level,
      i: id,
      bs: p.st,
      ab: p.ab?.[0],
      st: p.st.slice(0, 6).map((base, index) => encounterStatRange(base, level, index === 0).join('–')),
      mvs: movesAtLevel(p.ls, level),
      location: `Static encounter · ${marker} · ${zone} ${encounterHint(id, level, zone)}`.trim(),
      action: `data-static-id="${id}" data-level="${level}" data-zone="${esc(zone)}"`,
    };
    const team = [{ p, tm }];
    return renderTeamCards(team, computeTeamScouting(team, TYPES, TYPE_EFF, false), {
      fmtMeta: getFormatMeta('', false),
    });
  }

  function openTrainerModal(tid, highlightTmk, restoreScroll, keepShellHeight, cardMode) {
    if (!keepShellHeight) {
      _trmLockedShellH = 0;
    }
    if (!coreReady || !trMonsReady || !dexIdxReady) {
      prepareModal(
        () => {
          openTrainerModal(tid, highlightTmk, restoreScroll, keepShellHeight, cardMode);
        },
        { trainers: true, indexOnly: true },
      );
      return;
    }
    const tidStr = String(tid || '');
    const trainersMap = getTrainers();
    const tr = trainersMap[tidStr];
    if (!tr) {
      return;
    }

    const rawDiff = cardMode || document.documentElement.dataset.diff;
    const globalDiff = rawDiff === 'easy' || rawDiff === 'challenge' ? rawDiff : 'normal';
    const isChalNamed = /\(Challenge\)\s*$/i.test(String(tr.n || ''));
    const isNormNamed = /\(Normal\)\s*$/i.test(String(tr.n || ''));
    const hasPairedDiff = isChalNamed || isNormNamed;
    const activeDiff = isChalNamed ? 'challenge' : isNormNamed && globalDiff === 'challenge' ? 'normal' : globalDiff;

    const allMons = getTrainerMons();
    const mons = trainerParty(tr, activeDiff);
    const keys = mons.map(({ k }) => k);
    const stages = trainerStages(Number(tid), activeDiff);
    const selectedStage = trainerProgress.get(canonicalTrainerId(Number(tid)));
    const aces = stages.map((row) => Math.max(...keys.map((k) => getScaledMon(allMons[k], activeDiff, row.id).lv)));
    const progressHtml = stages.length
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
    const displayName = hasPairedDiff ? cleanTrainerName(tr.n) : String(tr.n || 'Trainer');
    const sprUri =
      tr.s != null && TR_SPR_IMG[String(tr.s)]
        ? TR_SPR_IMG[String(tr.s)]
        : 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';

    const jumpBtns = [];
    if (tr.z && MAPS_META[String(tr.z)] && tr.a !== `zone-${tr.z}`) {
      const _zmPins = MAPS_META[String(tr.z)].p || [];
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
              (_baseNm.length >= 3 && p.l && p.l.toLowerCase().includes(_baseNm))),
        );
      if (_hasTrainerOnMap) {
        jumpBtns.push(
          `<button type="button" class="gm-walk-btn is-sec" onclick="jumpToTrainerInGuide('zone-${tr.z}', true)" title="View Route Map"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-map"/></svg><span>Route Map</span></button>`,
        );
      }
    }
    if (tr.a) {
      const isZoneA = tr.a.startsWith('zone-') || tr.a.startsWith('boss-') || tr.a.startsWith('ch-');
      jumpBtns.push(
        `<button type="button" class="gm-walk-btn" onclick="jumpToTrainerInGuide('${esc(tr.a)}', ${isZoneA ? 'true' : 'false'})" title="Jump to this trainer in the Walkthrough"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Walkthrough</span><span class="gm-walk-arr" aria-hidden="true">→</span></button>`,
      );
    }

    const cardsHtml = renderTeamCards(mons, scouting, { highlightTmk, activeDiff, fmtMeta });

    const trTrkKey = trkKeyForTid(tidStr);
    const trDone = isTrk(trTrkKey);

    // Header right-side Difficulty Switcher (only when trainer supports difficulty scaling)
    const navHtml = scouting.hasDiffScaling
      ? `<div class="trm-diff-seg inline-flex items-center gap-0.5 p-[3px] bg-slate-100 [border:1px_solid_#dbe2ec] rounded-[9px]" role="radiogroup" aria-label="Battle difficulty">` +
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
      ? `<span class="trm-gym-badge inline-flex items-center gap-[5px] h-6 [padding:0_9px_0_4px] rounded-[7px] [background:linear-gradient(135deg,_#fffbeb_0%,_#fef3c7_100%)] [border:1px_solid_#f59e0b] text-amber-800 text-[11px] font-extrabold tracking-[.01em] whitespace-nowrap" title="${esc(badge.name)} · ${esc(badge.region)} Gym #${badge.num || ''}"><i class="gb-art trm-badge-art gb-bg-${esc(badge.slug)}" role="img" aria-label="${esc(badge.name)}"></i><span>${esc(badge.name)}</span></span>`
      : `<span class="trm-tag trm-role-tag">${esc(roleBase)}</span>`;

    const locLine = tr.loc
      ? `<span class="trm-loc inline-flex items-center gap-[5px] text-[12.5px] font-extrabold text-slate-900 min-w-0"><svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-pin"/></svg><span>${esc(tr.loc)}${tr.pin ? ` · Pin ${esc(tr.pin)}` : ''}</span></span>`
      : tr.ch
        ? `<span class="trm-loc inline-flex items-center gap-[5px] text-[12.5px] font-extrabold text-slate-900 min-w-0"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-compass"/></svg><span>${esc(tr.ch)}</span></span>`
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
      .join('<span class="trm-kpi-sep w-px h-[11px] bg-slate-300 shrink-0" aria-hidden="true"></span>');

    const scoutWeakHtml =
      scouting.weaknesses.length > 0
        ? scouting.weaknesses
            .map((w) => {
              const tName = TYPES[w.ti] || '';
              const quadNames = w.targets.filter((t) => t.mult >= 3.5).map((t) => t.name);
              const dblNames = w.targets.filter((t) => t.mult < 3.5).map((t) => t.name);
              const tipParts = [];
              if (quadNames.length > 0) {
                tipParts.push(`4×: ${quadNames.join(', ')}`);
              }
              if (dblNames.length > 0) {
                tipParts.push(`2×: ${dblNames.join(', ')}`);
              }
              const tip = `${tName} hits ${w.count}/${scouting.count} team members (${tipParts.join(' · ')})`;
              return `<span class="trm-scout-chip${w.quadCount > 0 ? ' is-quad' : ''}" title="${esc(tip)}">${tpill(w.ti)}<span class="trm-scout-cnt text-slate-900 font-extrabold">${w.count}/${scouting.count}</span>${w.quadCount > 0 ? '<span class="trm-scout-4x">4×</span>' : ''}</span>`;
            })
            .join('')
        : '<span class="trm-scout-none text-[11px] font-semibold text-slate-500">Balanced coverage  -  no shared weaknesses</span>';

    const threatBadges = [
      scouting.hasMega
        ? '<span class="trm-threat-pill is-mega"><svg class="ui-ic" aria-hidden="true"><use href="#ic-mega"/></svg>Mega Evo</span>'
        : '',
      scouting.hasShiny ? '<span class="trm-threat-pill is-shiny">✨ Shiny</span>' : '',
      scouting.minSpe > 0 && scouting.maxSpe > scouting.minSpe
        ? `<span class="trm-threat-pill is-spe" title="Team Speed range: ${scouting.minSpe} to ${scouting.maxSpe} (Fastest: ${esc(scouting.fastestName)})"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt"/></svg>Spe ${scouting.minSpe}–${scouting.maxSpe}</span>`
        : '',
    ]
      .filter(Boolean)
      .join('');

    const scoutHtml =
      `<div class="trm-scout flex items-center justify-between gap-y-2 gap-x-3 flex-wrap py-1.5 px-[11px] mb-0 rounded-[9px] bg-slate-50 [border:1px_solid_#e2e8f0]">` +
      `<div class="trm-scout-l"><span class="trm-scout-lbl text-[9.5px] font-black uppercase tracking-[.07em] text-slate-500 whitespace-nowrap">Team Weaknesses</span><div class="trm-scout-chips">${scoutWeakHtml}</div></div>${
        threatBadges ? `<div class="trm-scout-r">${threatBadges}</div>` : ''
      }</div>`;

    const heroCbHtml =
      `<label class="trk-pill-lbl trk-cb-only trm-hero-cb${trDone ? ' trk-done' : ''}" onclick="event.stopPropagation()" title="Mark trainer defeated" aria-label="Mark trainer defeated">` +
      `<input type="checkbox" class="trk-cb" data-trk="${esc(trTrkKey)}"${trDone ? ' checked' : ''}></label>`;

    const body =
      `<div class="trm-head shrink-0 [padding:12px_16px_10px] bg-white [border-bottom:1px_solid_#e2e8f0] z-2">` +
      `<div class="trm-hero${trDone ? ' trk-done' : ''}${isMajorBoss ? ' is-boss' : ''}" style="--trm-accent:${fmtMeta.accent}">` +
      `<div class="trm-ped w-15 h-15 rounded-[12px] shrink-0 [background:radial-gradient(circle_at_50%_42%,_color-mix(in_srgb,_var(--trm-accent,_#2563eb)_10%,_#ffffff)_0%,_#edf2f8_100%)] [border:1px_solid_#d4dde8] flex items-center justify-center [box-shadow:0_2px_6px_rgba(15,23,42,.06),_inset_0_1px_0_rgba(255,255,255,.95)]"><img class="trm-spr" src="${sprUri}" width="54" height="54" decoding="sync" alt="${esc(displayName)}"></div>` +
      `<div class="trm-info flex-[1_1_260px] min-w-0 flex flex-col gap-1.5">` +
      `<div class="trm-hero-top">${badgeHtml}<span class="trm-tag trm-fmt-tag ${fmtMeta.cls}">${esc(fmtMeta.label)}</span>${locLine}</div>` +
      `<div class="trm-kpi-row flex items-center gap-[9px] flex-wrap min-h-4.5 text-[11.5px] text-slate-500 font-semibold tabular-nums">${kpiItems}</div>${progressHtml}` +
      `</div>${heroCbHtml}</div>${scoutHtml}</div>` +
      `<div class="trm-team-scroll">${advice}<div class="trm-team${mons.length === 1 ? ' trm-team-1' : ''}">${cardsHtml}</div></div>`;

    const kicker = `${tr.ch ? `${tr.ch.toUpperCase()} · ` : ''}${fmtMeta.label.toUpperCase()} BATTLE`;
    const footActsHtml =
      jumpBtns.length > 0
        ? `<div class="gm-foot-acts inline-flex items-center gap-1.5 shrink-0 ml-auto">${jumpBtns.join('')}</div>`
        : `<span class="trm-foot-kbd inline-flex items-center gap-[5px] text-[10.5px] font-bold text-slate-500 whitespace-nowrap shrink-0"><kbd>Esc</kbd> Close</span>`;
    const footHtml =
      `<div class="gm-modal-foot trm-foot">` +
      `<span class="trm-foot-hint inline-flex items-center gap-1.5 min-w-0"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bulb"/></svg><span>Click any Pokémon, Ability, Held Item, or Move to inspect full details</span></span>${
        footActsHtml
      }</div>`;
    _showGuideModal(
      kicker,
      displayName,
      body,
      { t: 'tr', tid: tidStr, cardMode, hi: highlightTmk || '' },
      'tr',
      restoreScroll,
      navHtml,
      footHtml,
    );
    if (_trmLockedShellH > 0) {
      const gmEl = document.querySelector('#guide-modal');
      const shEl = gmEl ? gmEl.querySelector('.gm-shell') : null;
      if (shEl) {
        shEl.style.height = _trmLockedShellH + 'px';
      }
    }
  }

  let _dexAnimToken = 0;
  let _dexRomAnimTimer = 0;
  let _dexRomAnimState = null;

  function _stopDexRomAnim() {
    if (_dexRomAnimTimer) {
      clearTimeout(_dexRomAnimTimer);
      _dexRomAnimTimer = 0;
    }
    _dexRomAnimState = null;
  }

  function _drawRomAnimFrame(st) {
    if (!st?.cvs?.isConnected) {
      _stopDexRomAnim();
      return;
    }
    const { anim, ctx, imgData, isShiny, seqIdx } = st;
    const fi = anim.seq[seqIdx][0];
    const frame = anim.frames[fi];
    if (!frame) {
      return;
    }
    const pal = isShiny ? anim.palS : anim.palN;
    const out = imgData.data;
    const nBytes = frame.length;
    for (let i = 0, p = 0; i < nBytes; i++) {
      const bv = frame[i];
      const c0 = bv & 0xf;
      if (c0) {
        const q = c0 * 3;
        out[p] = pal[q];
        out[p + 1] = pal[q + 1];
        out[p + 2] = pal[q + 2];
        out[p + 3] = 255;
      } else {
        out[p + 3] = 0;
      }
      p += 4;
      const c1 = bv >> 4;
      if (c1) {
        const q = c1 * 3;
        out[p] = pal[q];
        out[p + 1] = pal[q + 1];
        out[p + 2] = pal[q + 2];
        out[p + 3] = 255;
      } else {
        out[p + 3] = 0;
      }
      p += 4;
    }
    ctx.putImageData(imgData, 0, 0);
  }

  function _startDexRomAnim(cvs, img, monKey, anim, isShiny) {
    _stopDexRomAnim();
    if (!cvs?.isConnected || !anim) {
      return;
    }
    cvs.width = anim.w;
    cvs.height = anim.h;
    const ctx = cvs.getContext('2d');
    if (!ctx) {
      return;
    }
    const imgData = ctx.createImageData(anim.w, anim.h);
    const st = { monKey, anim, cvs, ctx, imgData, isShiny, seqIdx: 0 };
    _dexRomAnimState = st;
    if (img) {
      img.hidden = true;
    }
    cvs.hidden = false;
    const step = () => {
      if (_dexRomAnimState !== st || !cvs.isConnected) {
        return;
      }
      _drawRomAnimFrame(st);
      const dur = anim.seq[st.seqIdx][1] || 100;
      st.seqIdx = (st.seqIdx + 1) % anim.seq.length;
      _dexRomAnimTimer = setTimeout(step, dur);
    };
    step();
  }

  function _applyDexHeroSprite(btn, isShiny) {
    if (!btn) {
      return;
    }
    const img = btn.querySelector('#dex-hero-spr-img');
    const cvs = btn.querySelector('#dex-hero-spr-cvs');
    const lbl = btn.querySelector('#dex-hero-spr-lbl');
    const monName = btn.dataset.monName || '';
    const monKey = btn.dataset.monKey || '';
    btn.dataset.shiny = isShiny ? '1' : '0';
    btn.setAttribute('aria-pressed', isShiny ? 'true' : 'false');
    btn.classList.toggle('shiny-box', isShiny);
    if (lbl) {
      lbl.innerHTML = isShiny ? replaceUiEmojis('✨ Shiny') : 'Normal';
    }
    // Instant 0ms in-place palette swap if the genuine ROM B2ST animation is already playing!
    if (_dexRomAnimState && _dexRomAnimState.monKey === monKey && cvs && !cvs.hidden) {
      _dexRomAnimState.isShiny = isShiny;
      _drawRomAnimFrame(_dexRomAnimState);
      return;
    }
    _stopDexRomAnim();
    if (cvs) {
      cvs.hidden = true;
    }
    if (img) {
      img.hidden = false;
    }

    const fallbackUri =
      (isShiny ? getShinyImg(monKey) || MON_IMG[monKey] : MON_IMG[monKey]) ||
      'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
    if (img) {
      if (img.getAttribute('src') !== fallbackUri) img.src = fallbackUri;
      img.alt = monName + (isShiny ? ' Shiny' : '');
    }
    const tok = ++_dexAnimToken;
    if (isShiny && !isShinyPackReady()) {
      ensureShinyPackLoaded()
        .then(() => {
          if (tok !== _dexAnimToken || !img?.isConnected || img.hidden) {
            return;
          }
          if (img.src.includes('/shiny/') || img.src.startsWith('data:')) {
            const u = getShinyImg(monKey);
            if (u && !img.src.endsWith('.gif')) {
              img.src = u;
            }
          }
        })
        .catch(() => {});
    }
    // Priority 1: 100% genuine in-game Boundless Black 2 Redux B2ST pixel-art animation from ROM!
    if (hasRomAnimation(monKey)) {
      loadRomAnimation(monKey)
        .then((anim) => {
          if (tok !== _dexAnimToken || !cvs?.isConnected) {
            return;
          }
          if (anim) {
            _startDexRomAnim(cvs, img, monKey, anim, isShiny);
          }
        })
        .catch(() => {});
      return;
    }
    // Priority 2: Authentic Gen 5 DS pixel-art `gen5ani` GIF for vanilla Gen 1-5 species
    resolveAnimatedSpriteUrl(monName, isShiny)
      .then((animUrl) => {
        if (tok !== _dexAnimToken || !img?.isConnected) {
          return;
        }
        if (animUrl) {
          img.src = animUrl;
        }
        resolveAnimatedSpriteUrl(monName, !isShiny).catch(() => {});
      })
      .catch(() => {});
  }
  function toggleDexModalShiny(btn) {
    if (!btn) {
      return;
    }
    const nextShiny = btn.dataset.shiny !== '1';
    _applyDexHeroSprite(btn, nextShiny);
  }

  /**
   * Open a Pokédex sheet with the encounter moveset for a static / gift / wild legendary,
   * matching the trainer-Pokémon battle tab.
   * opts: { lv, zone, place, kind, cat, hint, title }
   */
  function openStaticEncounterModal(pidx, opts, restoreScroll) {
    if (!coreReady || !dexReady || (!getIdMapSync() && !opts?.anchorsTried)) {
      prepareModal(
        () => {
          openStaticEncounterModal(pidx, { ...opts, anchorsTried: true }, restoreScroll);
        },
        { anchors: true, extras: true },
      );
      return;
    }
    const p = DEX_BY_I[pidx];
    if (!p) {
      return;
    }
    const o = opts || {};
    const lvRaw = o.lv;
    const lvNum = typeof lvRaw === 'number' ? lvRaw : Number.parseInt(String(lvRaw || '').replace(/[^\d].*$/, ''), 10);
    const lv = Number.isFinite(lvNum) && lvNum > 0 ? lvNum : 0;
    const kind = o.kind === 'gift' || o.kind === 'egg' ? 'gift' : 'static';
    const zone = String(o.zone || o.place || o.tr || '').trim();
    const cat = String(o.cat || (kind === 'gift' ? 'Gift Pokémon' : 'Static Encounter')).trim();
    const title = String(o.title || cat).trim();
    if (!lv && kind === 'static') {
      openDexModal(p.i);
      return;
    }
    const mvs = movesAtLevel(p.ls, lv || 1);
    const payload = {
      kind,
      tr: zone || title,
      title,
      md: zone || title,
      lv: lv || 1,
      mvs,
      bs: (p.st || []).slice(0, 6),
      ab: (p.ab && p.ab[0]) || '',
      guideGift: o.guideGift,
      sh: Boolean(o.shiny),
      hint: o.hint || (o.guideGift ? '' : encounterHint(p.i, lv, zone)),
      isEgg: o.kind === 'egg' || Boolean(o.isEgg),
      cat,
    };
    openDexModal(p.i, '', restoreScroll, payload, o.anchorsTried);
  }

  const showStaticChoices = (zid, pinIdx, choices) => {
    const zone = MAPS_META[zid].t;
    const actions = choices
      .map(
        ({ id, level }) =>
          `<button class="gm-walk-btn" data-static-id="${id}" data-level="${level}" data-zone="${esc(zone)}">${esc(DEX_BY_I[id].n)} · Lv ${level}</button>`,
      )
      .join('');
    const label = getActiveMapPins(zid)[pinIdx].l;
    const ambush = /Foongus/iu.test(label)
      ? `<p>Inspect the fake Poké Ball at the marked spot. The map does not specify which species or level appears.</p>${[
          'foongus',
          'amoonguss',
        ]
          .map(
            (name) =>
              `<button class="gm-walk-btn" data-dex="${DEX_BY_NAME[name]}">${esc(DEX_BY_I[DEX_BY_NAME[name]].n)}</button>`,
          )
          .join('')}`
      : esc(label);
    _showGuideModal(
      'STATIC ENCOUNTER',
      zone,
      `<div class="flex flex-wrap gap-3 p-4">${actions || ambush}</div>`,
      { t: 'static', zid, pinIdx },
      'static',
    );
  };

  function openStaticFromAtlasPin(zid, pinIdx) {
    if (!coreReady || !dexReady) {
      prepareModal(
        () => {
          openStaticFromAtlasPin(zid, pinIdx);
        },
        { anchors: true, extras: true },
      );
      return;
    }
    const pins = getActiveMapPins(zid);
    const p = pins && pins[pinIdx];
    if (!p || (p.k !== 'static' && p.k !== 'gift')) {
      return;
    }
    const lbl = cleanPin(p.l || '');
    if (p.k === 'static') {
      const zone = MAPS_META[zid].t;
      const choices = staticChoices(lbl, DEX_BY_NAME);
      if (choices.length === 1) {
        const [{ id, level }] = choices;
        openStaticEncounterModal(id, { lv: level, zone });
        return;
      }
      showStaticChoices(zid, pinIdx, choices);
      return;
    }
    const m = /^(?:Static|Gift)\s*:\s*(.+?)(?:\s*\((?:Lv\.?\s*)?(\d+)(?:\s*[–-]\s*\d+)?\))?\s*$/i.exec(lbl);
    const name = (m ? m[1] : lbl.replace(/^(?:Static|Gift)\s*:\s*/i, '')).trim();
    const lv = m && m[2] ? Number(m[2]) : 0;
    const nk = name.toLowerCase().replaceAll(/[^a-z0-9]+/g, '');
    let pidx = (DEX_BY_NAME && (DEX_BY_NAME[nk] || DEX_BY_NAME[name] || DEX_BY_NAME[name.toLowerCase()])) || 0;
    if (!pidx) {
      const hit = (DEX || []).find((d) => d.n === name || String(d.n).toLowerCase() === name.toLowerCase());
      if (hit) {
        pidx = hit.i;
      }
    }
    if (!pidx) {
      return;
    }
    openStaticEncounterModal(pidx, {
      lv,
      zone: cleanPin(p.s || '') || undefined,
      kind: p.k,
      cat: p.k === 'gift' ? 'Gift Pokémon' : 'Static Encounter',
      hint: cleanPin(p.s || ''),
      title: p.k === 'gift' ? 'Gift Pokémon' : 'Static Encounter',
    });
  }

  function openStaticFromLegCard(card) {
    if (!card) {
      return;
    }
    const pidx = Number(card.dataset.dex);
    if (!pidx) {
      return;
    }
    let lv = Number(card.dataset.staticLv);
    if (!Number.isFinite(lv) || lv <= 0) {
      const pill = (card.querySelector('.gp-lv-pill')?.textContent || '').trim();
      const m = pill.match(/Lv\.?\s*(\d+)/i);
      lv = m ? Number(m[1]) : 0;
    }
    const zoneAttr = (card.dataset.staticZone || '').trim();
    const catEl = card.querySelector('.dex-cat');
    let zone = zoneAttr;
    let cat = (card.dataset.staticCat || '').trim();
    if (catEl) {
      const raw = catEl.textContent.replace(/^📍\s*/, '').trim();
      const parts = raw.split(/\s*·\s*/);
      if (!zone) {
        zone = (parts[0] || '').trim();
      }
      if (!cat) {
        cat = (parts[1] || card.querySelector('.leg-cat-tag')?.textContent || '').trim();
      }
    }
    const kind = (card.dataset.staticKind || card.dataset.cat || 'static').toLowerCase();
    const hint = (
      card.querySelector('.dex-desc-snip')?.getAttribute('title') ||
      card.querySelector('.dex-desc-snip')?.textContent ||
      ''
    ).trim();
    openStaticEncounterModal(pidx, {
      lv,
      zone,
      cat,
      kind,
      hint,
      shiny: !!card.querySelector('[data-mon-shiny]'),
      title: cat || 'Static Encounter',
    });
  }

  /** @param {Readonly<{kind?: string;isEgg?:boolean;cat?:string;title?:string;tr:string;md:string;nat?:string}> | null} tm - Selected battle information.
   * @param {string} category - Species category.
   * @returns {string} Modal heading.
   */
  function dexKicker(tm, category) {
    if (!tm) {
      return category?.toUpperCase() || 'POKÉDEX';
    }
    if (tm.kind === 'gift') {
      return tm.isEgg ? 'MYSTERY GIFT EGG' : 'MYSTERY GIFT';
    }
    if (tm.kind === 'static') {
      return String(tm.cat || tm.title || 'STATIC ENCOUNTER').toUpperCase();
    }
    if (tm.kind === 'trade') {
      return `IN-GAME TRADE · ${String(tm.nat || 'HARDY').toUpperCase()}`;
    }
    if (tm.kind === 'party') {
      return `${String(tm.tr || 'ACTIVE PARTY').toUpperCase()} · ${String(tm.nat || 'HARDY').toUpperCase()}`;
    }
    return `${tm.tr.toUpperCase()} · ${tm.md.toUpperCase()}`;
  }

  /** Trade IVs in ROM order HP/Atk/Def/Spe/SpA/SpD → display order HP/Atk/Def/SpA/SpD/Spe. */
  function tradeIvsToDisplay(raw) {
    const iv = (raw || []).map((n) => Number(n) || 0);
    while (iv.length < 6) {
      iv.push(0);
    }
    return [iv[0], iv[1], iv[2], iv[4], iv[5], iv[3]];
  }

  function calcTradeStats(bs, iv, ev, lv, pi, mi) {
    const st = [];
    for (let i = 0; i < 6; i++) {
      let v;
      if (i === 0) {
        v = bs[0] === 1 ? 1 : Math.floor(((2 * bs[0] + iv[0] + Math.floor((ev[0] || 0) / 4)) * lv) / 100) + lv + 10;
      } else {
        v = Math.floor(((2 * bs[i] + iv[i] + Math.floor((ev[i] || 0) / 4)) * lv) / 100) + 5;
        if (i === pi) {
          v = Math.floor((v * 110) / 100);
        } else if (i === mi) {
          v = Math.floor((v * 90) / 100);
        }
      }
      st.push(v);
    }
    return st;
  }

  function scrapeTradeMonFields(el) {
    const card = el.closest?.('.trc-card, .tr-card, .gift-page.is-trade');
    const lvFromPill = Number(
      (/Lv\.?\s*(\d+)/i.exec(el.querySelector?.('.gp-lv-pill')?.textContent || '') || [])[1] || 0,
    );
    const lv = Number(el.dataset.tradeLv) || lvFromPill || 0;
    let nat = (el.dataset.tradeNat || '').trim();
    let ab = (el.dataset.tradeAb || '').trim();
    let item = (el.dataset.tradeItem || '').trim();
    let loc = (el.dataset.tradeLoc || '').trim();
    let ivRaw = (el.dataset.tradeIvs || '')
      .split(/[/,]/)
      .map((s) => Number.parseInt(s.trim(), 10))
      .filter((n) => Number.isFinite(n));

    if (card) {
      if (!loc) {
        loc = (
          card.querySelector('.trc-loc, .tr-loc, .gp-claim-v')?.textContent ||
          card.querySelector('.gp-kicker')?.getAttribute('title') ||
          ''
        )
          .replace(/^🤝\s*/, '')
          .trim();
      }
      const specs = card.querySelector('.trc-specs, .tr-specs');
      if (specs) {
        if (!nat) {
          const boldTxt = (specs.querySelector('span > b')?.textContent || '').trim();
          // Appendix cards: <b>Modest</b>. Walkthrough cards: <b>Nature:</b> Modest.
          if (boldTxt && !boldTxt.endsWith(':') && !/^Nature$/iu.test(boldTxt)) {
            nat = boldTxt;
          } else {
            const labeled = /Nature:\s*([A-Za-z]+)/iu.exec(specs.textContent || '');
            nat = (labeled?.[1] || '').trim();
          }
        }
        if (!ab) {
          ab = (specs.querySelector('[data-ab-link]')?.textContent || '').trim();
        }
        if (!item) {
          item = (specs.querySelector('[data-item-link] b, [data-item-link]')?.textContent || '').trim();
        }
        if (ivRaw.length < 6) {
          const code = specs.querySelector('code')?.textContent || '';
          ivRaw = code
            .split(/[/,]/)
            .map((s) => Number.parseInt(s.trim(), 10))
            .filter((n) => Number.isFinite(n));
        }
      }
      // Full-page trade spread: ability/nature live on the hero line.
      if (!ab) {
        ab = (card.querySelector('.gp-ab-line [data-ab-link]')?.textContent || '').trim();
      }
      if (!nat && !el.dataset.tradeNat) {
        const abLine = card.querySelector('.gp-ab-line')?.textContent || '';
        const m = /·\s*([A-Za-z]+)(?:\s*·|$)/.exec(abLine);
        if (m) {
          nat = m[1].trim();
        }
      }
      if (ivRaw.length < 6) {
        const bst = card.querySelector('.gp-bst-line code')?.textContent || '';
        ivRaw = bst
          .split(/[/,]/)
          .map((s) => Number.parseInt(s.trim(), 10))
          .filter((n) => Number.isFinite(n));
      }
    }
    return { lv: lv || 1, nat: nat || 'Hardy', ab, item, loc, ivRaw };
  }

  function openTradeMonFromEl(el, restoreScroll, triedExtras = false) {
    if (!el) {
      return;
    }
    const pidx = Number(el.dataset.dex);
    if (!pidx) {
      return;
    }
    if (!coreReady || !dexReady) {
      prepareModal(
        () => {
          openTradeMonFromEl(el, restoreScroll, true);
        },
        { extras: true },
      );
      return;
    }
    const p = DEX_BY_I[pidx];
    if (!p) {
      return;
    }
    const { lv, nat, ab, item, loc, ivRaw } = scrapeTradeMonFields(el);
    const iv = tradeIvsToDisplay(ivRaw.length >= 6 ? ivRaw : [0, 0, 0, 0, 0, 0]);
    const ev = [0, 0, 0, 0, 0, 0];
    const natId = findNatureId(nat);
    const { plus: pi, minus: mi } = getNatureMultipliers(natId);
    const bs = (p.st || []).slice(0, 6);
    const st = calcTradeStats(bs, iv, ev, lv, pi, mi);
    const mvs = movesAtLevel(p.ls, lv);
    const where = loc || 'In-Game Trade';
    openDexModal(
      p.i,
      '',
      restoreScroll,
      {
        kind: 'trade',
        i: p.i,
        n: p.n,
        lv,
        nat,
        pi,
        mi,
        iv,
        ev,
        bs,
        st,
        ab: ab || (p.ab && p.ab[0]) || '',
        it: item || '',
        itKey: (item || '').toLowerCase().replaceAll(/[^a-z0-9]/g, ''),
        mvs,
        tr: where,
        md: `Trade · Lv ${lv}`,
        title: 'In-Game Trade',
        cat: 'In-Game Trade',
        hint: where,
      },
      triedExtras,
    );
  }

  function openDexModal(pidx, trMonKey, restoreScroll, customMon, triedExtras = false, cardMode, shiny = false) {
    const needExtras = !triedExtras && (!getTutorsSync() || !getWildHeldSync());
    if (!coreReady || !dexReady || (trMonKey && !trMonsReady) || needExtras) {
      prepareModal(
        () => {
          openDexModal(pidx, trMonKey, restoreScroll, customMon, true, cardMode, shiny);
        },
        {
          trainers: Boolean(trMonKey),
          extras: needExtras,
        },
      );
      return;
    }
    const rawTm = trMonKey ? getTrainerMons()[trMonKey] : null;
    const tm = rawTm ? { ...getScaledMon(rawTm, cardMode), cardMode } : customMon || null;
    if (tm && trMonKey) {
      tm._slot = trMonKey.split(':')[1] || '';
      tm._tmk = trMonKey;
    }
    const p = DEX_BY_I[pidx] || (tm ? DEX_BY_I[tm.i] : null);
    if (!p) {
      return;
    }
    const gm = document.querySelector('#guide-modal');
    const alreadyDex = isModalOpen(gm) && gm.dataset.mtype === 'dex';
    let wantTab = alreadyDex ? _dexActiveTab : 'ls';
    if (tm?.mvs?.length) {
      wantTab = 'act';
    }
    const initShiny = shiny || Boolean(tm?.sh);
    const ready = preparedEncounter;
    const sheet =
      !tm &&
      !initShiny &&
      !alreadyDex &&
      ready?.id === p.i &&
      ready.width === innerWidth &&
      ready.height === innerHeight &&
      ready.lang === document.documentElement.lang &&
      ready.caught === isTrk('mon:' + p.i)
        ? ready.sheet
        : renderDexSheet(p, tm, wantTab, initShiny);
    _dexActiveTab = sheet.activeTab;
    const isGift = Boolean(tm?.kind === 'gift');
    const isStatic = Boolean(tm?.kind === 'static');
    const isTrade = Boolean(tm?.kind === 'trade');
    const isParty = Boolean(tm?.kind === 'party');
    const kicker = dexKicker(tm, p.ct);
    const title = isGift
      ? `${p.n}  -  Lv ${tm.lv || 1}${tm.isEgg ? ' (Egg)' : ''}`
      : isStatic
        ? `${p.n}  -  Lv ${tm.lv || '?'}${tm.md ? ` · ${tm.md}` : ''}`
        : isTrade
          ? `${p.n}  -  Lv ${tm.lv || '?'}${tm.tr ? ` · ${tm.tr}` : ''}`
          : isParty
            ? `${tm.nick && tm.nick !== p.n ? `${tm.nick} (${p.n})` : p.n}  -  Lv ${tm.lv || 50}`
            : tm
              ? `${p.n}  -  Lv ${tm.lv}`
              : `#${String(p.d).padStart(3, '0')} ${p.n}`;
    const prepared = _showGuideModal(
      kicker,
      title,
      sheet.body,
      { t: 'dex', i: p.i, tr: trMonKey || '', cardMode, shiny, cm: customMon ? tm : null },
      'dex',
      restoreScroll,
      renderDexNavBars(p, tm),
      sheet.foot,
    );
    for (const pane of gm.querySelectorAll('table[data-mv-pane]:not(.active)')) {
      const render = sheet.renderRows[pane.dataset.mvPane];
      if (render) deferredRows.set(pane, render);
    }
    const heroSprBtn = document.querySelector('#dex-hero-spr-btn');
    if (heroSprBtn) {
      _applyDexHeroSprite(heroSprBtn, initShiny);
    }
    if (!prepared) balanceDexSheetCols();
  }

  const _DEX_FORM_SUFFIX = {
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
  function _displayDexName(p) {
    if (!p) {
      return '';
    }
    const suf = _DEX_FORM_SUFFIX[p.i];
    return suf ? `${p.n} (${suf})` : p.n;
  }
  function _gmMonTileHtml(p, metaBadgeHtml, extraAttr) {
    const dispNm = _displayDexName(p);
    const spr = MON_IMG[p.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
    const typeBadges = (p.t || []).map(tpill).join('');
    return (
      `<div role="button" tabindex="0" data-keyboard-action class="gm-mon-tile flex items-center gap-2 [padding:6px_9px_6px_6px] bg-white [border:1px_solid_#e2e8f0] rounded-[8px] cursor-pointer min-w-0 [transition:border-color_.13s,_background_.13s,_transform_.12s]" data-dex="${p.i}" data-q="${esc(dispNm.toLowerCase())}"${extraAttr || ''}>` +
      `<img class="gm-tile-spr w-8.5 h-8.5 object-contain [image-rendering:pixelated] shrink-0" src="${spr}" alt="${esc(dispNm)}" decoding="sync">` +
      `<div class="gm-mon-tile-info">` +
      `<div class="gm-mon-tile-top flex items-center justify-between gap-[5px] min-w-0"><span class="gm-mon-tile-nm" title="${esc(dispNm)}">${esc(dispNm)}</span>${metaBadgeHtml || ''}</div>` +
      `<div class="gm-mon-tile-sub flex items-center gap-[3px] text-[10.5px] font-bold text-sky-700">${typeBadges}</div>` +
      `</div></div>`
    );
  }
  // Search the complete dataset, but only build sprites and type badges near the viewport.
  const tileBatch = 48;
  const tileFilters = new WeakMap();
  function tileMarkup({ p, badge, tab }) {
    return _gmMonTileHtml(p, badge, ` data-gm-item="1" data-gm-tab="${tab}"`);
  }
  function firstTiles(rows, tab) {
    return rows
      .filter((row) => tab === 'all' || row.tab === tab)
      .slice(0, tileBatch)
      .map(tileMarkup)
      .join('');
  }
  function bindTileGrid(rows) {
    const grid = document.querySelector('#gm-body .gm-mon-grid');
    if (!grid) return;
    const root = grid.closest('.gm-comp-sec');
    const empty = grid.querySelector('.gm-empty-state');
    let matches = rows.filter((row) => root.dataset.activeTab === 'all' || root.dataset.activeTab === row.tab);
    let count = grid.childElementCount - 1;
    const append = () => {
      if (count >= matches.length) return;
      const batch = matches.slice(count, count + tileBatch);
      empty.insertAdjacentHTML('beforebegin', batch.map(tileMarkup).join(''));
      count += batch.length;
      _updateOneScrollEdge(grid);
    };
    grid.addEventListener(
      'scroll',
      () => {
        if (grid.scrollHeight - grid.scrollTop < grid.clientHeight * 2) append();
      },
      { passive: true },
    );
    grid.addEventListener('focusin', (event) => {
      if (event.target.closest('.gm-mon-tile')?.nextElementSibling === empty) append();
    });
    tileFilters.set(root, (query) => {
      const tab = root.dataset.activeTab;
      matches = rows.filter(
        (row) => (tab === 'all' || row.tab === tab) && (!query || _displayDexName(row.p).toLowerCase().includes(query)),
      );
      grid.replaceChildren(empty);
      empty.hidden = matches.length !== 0;
      grid.scrollTop = 0;
      count = 0;
      append();
    });
  }
  function _gmFilterList(inp) {
    const root = inp?.closest('.gm-comp-sec');
    if (!root) {
      return;
    }
    const q = String(inp.value || '')
      .trim()
      .toLowerCase();
    if (tileFilters.has(root)) {
      tileFilters.get(root)(q);
      return;
    }
    const activeTab = root.dataset.activeTab || 'all';
    const items = root.querySelectorAll('[data-gm-item]');
    let shown = 0;
    items.forEach((el) => {
      const tabOk = activeTab === 'all' || (el.dataset.gmTab || '') === activeTab;
      const qOk = !q || (el.dataset.q || '').includes(q);
      const vis = tabOk && qOk;
      el.hidden = !vis;
      if (vis) {
        shown++;
      }
    });
    const emptyEl = root.querySelector('.gm-empty-state');
    if (emptyEl) {
      emptyEl.hidden = shown > 0;
    }
    const sc = root.querySelector('.gm-list-scroll');
    if (sc) {
      sc.scrollTop = 0;
      _updateOneScrollEdge(sc);
    }
  }
  function _gmSwitchCompTab(btn, tabKey) {
    const root = btn?.closest('.gm-comp-sec');
    if (!root) {
      return;
    }
    root.dataset.activeTab = tabKey;
    root.querySelectorAll('.gm-seg-btn').forEach((b) => {
      const on = b === btn;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    const inp = root.querySelector('.gm-search-inp');
    if (!inp && tileFilters.has(root)) {
      tileFilters.get(root)('');
      return;
    }
    if (inp) {
      _gmFilterList(inp);
    } else {
      const items = root.querySelectorAll('[data-gm-item]');
      let shown = 0;
      items.forEach((el) => {
        const vis = tabKey === 'all' || (el.dataset.gmTab || '') === tabKey;
        el.hidden = !vis;
        if (vis) {
          shown++;
        }
      });
      const emptyEl = root.querySelector('.gm-empty-state');
      if (emptyEl) {
        emptyEl.hidden = shown > 0;
      }
      const sc = root.querySelector('.gm-list-scroll');
      if (sc) {
        sc.scrollTop = 0;
        _updateOneScrollEdge(sc);
      }
    }
  }

  let _TM_BY_MID = null;
  function _getTmIndexForMid(mid) {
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

  function openItemModal(itemKey, restoreScroll) {
    if (!coreReady || !dexIdxReady) {
      prepareModal(
        () => {
          openItemModal(itemKey, restoreScroll);
        },
        { indexOnly: true },
      );
      return;
    }
    const ik = String(itemKey || '')
      .normalize('NFD')
      .replaceAll(/[\u0300-\u036F]/g, '')
      .toLowerCase()
      .replaceAll(/[^a-z0-9]/g, '');
    const it = ITEMS_DB[ik];
    if (!it) {
      return;
    }
    const [nm, prRx, prBs, desc, srcs, tmMid, megaPidx] = it;
    const ic = ITEM_ICONS[ik]
      ? `<div class="gm-item-ped w-13 h-13 rounded-[10px] shrink-0 bg-white [border:1px_solid_#cbd5e1] flex items-center justify-center"><img src="${ITEM_ICONS[ik]}" alt="${esc(nm)}" decoding="sync"></div>`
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
        `<div class="gm-mega-card flex items-center justify-between gap-3 shrink-0 [background:linear-gradient(135deg,_#fffbeb_0%,_#fef3c7_100%)] [border:1px_solid_#f59e0b] rounded-[11px] py-2.5 px-3.5 mb-0 cursor-pointer [transition:transform_.13s,_box-shadow_.13s]" data-dex="${mp.i}">` +
        `<div class="gm-mega-l flex items-center gap-[11px] min-w-0">` +
        `<img class="gm-mega-spr" src="${mUri}" alt="${esc(mp.n)}" decoding="sync">` +
        `<div class="min-w-0">` +
        `<div class="gm-mega-k">💎 Mega Evolution Target</div>` +
        `<div class="gm-mega-nm">${esc(mp.n)}</div>` +
        `<div class="gm-mega-sub flex items-center gap-1.5 flex-wrap text-[11.5px] text-slate-700">${mp.t.map(tpill).join('')}<span>BST <b>${mp.st[6]}</b> · ${esc(mp.ab[0] || '')}</span></div>` +
        `</div></div>` +
        `<span class="gm-mega-cta shrink-0 text-[11px] font-black py-1 px-2.5 rounded-full bg-amber-500 text-zinc-950 whitespace-nowrap">Inspect →</span></div>`;
    }
    if (tmMid && MOVES[tmMid]) {
      const mv = MOVES[tmMid];
      const bp = mv[3] > 1 ? mv[3] : mv[3] === 1 ? 'Var' : ' - ';
      const acc = mv[4] >= 1 && mv[4] <= 100 ? `${mv[4]}%` : ' - ';
      const _normD = (s) =>
        String(s || '')
          .toLowerCase()
          .replaceAll(/[^a-z0-9]+/g, ' ')
          .trim();
      const _d1 = _normD(desc);
      const _d2 = _normD(mv[6]);
      const _isDupDesc = !_d2 || _d1 === _d2 || _d1.slice(0, 32) === _d2.slice(0, 32);
      const mvDesc = _isDupDesc ? '' : mv[6];
      extraHtml +=
        `<div class="gm-comp-card gm-tm-link-card" data-move-link="${tmMid}">` +
        `<div class="gm-mv-head flex items-center justify-between gap-2.5 flex-wrap pb-[9px] [border-bottom:1px_solid_#e2e8f0]">` +
        `<div class="gm-mv-badges inline-flex items-center gap-1.5 flex-wrap">${tpill(mv[1])} ${catImg(mv[2])}<span class="gm-tm-mv-nm text-[12.5px] font-bold text-slate-700">Teaches <b>${esc(mv[0])}</b></span></div>` +
        `<div class="gm-mv-stats-inline">` +
        `<span class="gm-stat-chip inline-flex items-baseline gap-[5px] py-[3px] px-[9px] rounded-[7px] bg-white [border:1px_solid_#cbd5e1] text-[11px] leading-[1.25]"><span>BP</span><b>${bp}</b></span>` +
        `<span class="gm-stat-chip inline-flex items-baseline gap-[5px] py-[3px] px-[9px] rounded-[7px] bg-white [border:1px_solid_#cbd5e1] text-[11px] leading-[1.25]"><span>Acc</span><b>${acc}</b></span>` +
        `<span class="gm-stat-chip inline-flex items-baseline gap-[5px] py-[3px] px-[9px] rounded-[7px] bg-white [border:1px_solid_#cbd5e1] text-[11px] leading-[1.25]"><span>PP</span><b>${mv[5] || ' - '}</b></span>` +
        `<span class="gm-link-cta text-[11px] font-extrabold text-blue-600 ml-0.5 whitespace-nowrap">Inspect Move →</span>` +
        `</div></div>${mvDesc ? `<p class="gm-effect-txt gm-effect-sub">${esc(mvDesc)}</p>` : ''}</div>`;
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
      if (qtyM) {
        qtyTxt = qtyM[1].replaceAll(/\s+/g, '');
        bodyTxt = bodyTxt.slice(0, qtyM.index).trim();
      }

      // Split parenthetical subtitle or em-dash subtitle cleanly for fast scanning
      let mainTitle = bodyTxt;
      let subTitle = '';
      const parenM = /^(.+?)\s*\(([^()]{3,})\)\s*$/.exec(bodyTxt);
      if (parenM && parenM[1].trim().length >= 3) {
        mainTitle = parenM[1].trim();
        subTitle = parenM[2].trim();
      } else if (bodyTxt.includes('  -  ')) {
        const idxDash = bodyTxt.indexOf('  -  ');
        mainTitle = bodyTxt.slice(0, idxDash).trim();
        subTitle = bodyTxt.slice(idxDash + 3).trim();
      }
      if (fullTip && fullTip !== mainTitle && fullTip !== bodyTxt && !subTitle && mainTitle.endsWith('…')) {
        mainTitle = fullTip;
      }

      const anc =
        _resolveItemSourceAnchor(st, ik, fullTip) || (fullTip ? _resolveItemSourceAnchor(fullTip, ik, st) : '');
      const jumpAttr = anc ? ` data-guide-jump="${esc(anc)}"` : '';
      const linkCls = anc ? ' is-link' : '';
      const tipAttr = fullTip && fullTip !== mainTitle && fullTip !== subTitle ? ` title="${esc(fullTip)}"` : '';
      const badgeHtml = `<span class="gm-loc-badge ${badgeCls}"><svg class="ui-ic" aria-hidden="true"><use href="#ic-${badgeIc}"/></svg><span>${badgeLbl}</span></span>`;
      const subHtml = subTitle
        ? `<span class="gm-loc-sub text-[11px] font-semibold text-slate-500 leading-[1.3] whitespace-nowrap overflow-hidden text-ellipsis">${esc(subTitle)}</span>`
        : '';
      const rightHtml =
        qtyTxt || anc
          ? `<span class="gm-loc-right">${qtyTxt ? `<span class="gm-loc-qty inline-flex items-center justify-center h-5 py-0 px-[7px] rounded-full text-[10.5px] font-black tabular-nums bg-slate-100 [border:1px_solid_#cbd5e1] text-slate-700">${esc(qtyTxt)}</span>` : ''}${anc ? '<span class="gm-loc-arrow" aria-hidden="true">→</span>' : ''}</span>`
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
        : `<div class="gm-sec-ttl">📍 Where to Find / Buy <span class="gm-sec-cnt inline-flex items-center justify-center min-w-5 h-4.5 py-0 px-1.5 rounded-full text-[10px] font-black bg-slate-200 text-slate-700 tabular-nums">${srcItems.length}</span></div>`;
    const itemSearch =
      srcItems.length >= 6
        ? `<input type="search" class="gm-search-inp" placeholder="Filter locations…" oninput="_gmFilterList(this)" aria-label="Filter item locations">`
        : '';
    const srcSecHtml =
      srcItems.length > 0
        ? `<div class="gm-comp-sec" data-active-tab="all">` +
          `<div class="gm-comp-toolbar flex items-center justify-between gap-2 flex-wrap shrink-0">${itemTabs}${itemSearch}</div>` +
          `<div class="sc-shell gm-list-shell gm-list-clean"><div class="gm-loc-rows gm-list-scroll sc-mask-y">${srcItems.map((x) => x.html).join('')}<div class="gm-empty-state" hidden>No matching locations.</div></div></div>` +
          `</div>`
        : `<div class="gm-empty-box py-4 px-3.5 rounded-[10px] [border:1px_dashed_#cbd5e1] bg-slate-50 text-[12.5px] text-slate-500 text-center">Obtained via story events, gifts, or NPCs  -  check chapter checklists &amp; maps.</div>`;
    const body =
      `<div class="gm-comp-card gm-item-hero">${ic}<div class="gm-item-info flex-1 min-w-0 flex flex-col gap-1.5"><p class="gm-effect-txt">${esc(desc || 'In-game item.')}</p>` +
      `<div class="gm-price-row">${prPill}${srcs.length ? `<span class="gm-meta-pill">${srcs.length} ${srcs.length === 1 ? 'Location' : 'Locations'}</span>` : ''}</div>` +
      `</div></div>${extraHtml}${srcSecHtml}`;
    const itemFootHtml = primaryItemAnc
      ? `<div class="gm-modal-foot"><span class="trm-foot-hint inline-flex items-center gap-1.5 min-w-0"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bulb"/></svg><span>Click any location above to jump directly to its map or section</span></span><div class="gm-foot-acts inline-flex items-center gap-1.5 shrink-0 ml-auto"><button type="button" class="gm-walk-btn" onclick="jumpToGuideAnchor('${esc(primaryItemAnc)}')" title="Jump to primary location in the Walkthrough"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Walkthrough</span><span class="gm-walk-arr" aria-hidden="true">→</span></button></div></div>`
      : '';
    _showGuideModal('ITEM DIRECTORY', nm, body, { t: 'item', k: ik }, 'item', restoreScroll, '', itemFootHtml);
  }

  function openMoveModal(mid, restoreScroll, _sprTried) {
    if (!coreReady || !dexReady || (!isSpritePackReady() && !_sprTried)) {
      prepareModal(
        () => {
          openMoveModal(mid, restoreScroll, true);
        },
        { sprites: true },
      );
      return;
    }
    const mv = MOVES[mid];
    if (!mv) {
      return;
    }
    const [nm, tp, cat, bp, acc, pp, desc, rxNote, tmLbl] = mv;
    const bpStr = bp > 1 ? String(bp) : bp === 1 ? 'Var' : ' - ';
    const accStr = acc >= 1 && acc <= 100 ? `${acc}%` : ' - ';
    const ppStr = pp ? String(pp) : ' - ';
    const tmBadge = tmLbl
      ? `<span class="clk-inline gm-tm-pill" data-item-link="${esc(tmLbl.toLowerCase())}">💿 ${esc(tmLbl)} →</span>`
      : '';

    let pack = _MOVE_LEARNERS_CACHE[mid];
    if (!pack) {
      const lvList = [];
      const tmList = [];
      const eggList = [];
      const seenLv = new Set();
      const seenTm = new Set();
      const seenEgg = new Set();
      const tmRefs = _getTmIndexForMid(Number(mid));
      for (const p of DEX) {
        if (p.m) {
          continue;
        }
        const isCosmForm = /\(Form\s*\d+\)$/i.test(p.n);
        const hit = (p.ls || []).find((x) => x[1] == mid);
        if (hit) {
          const dk = `${p.d}:${hit[0]}`;
          if (!isCosmForm || !seenLv.has(dk)) {
            seenLv.add(dk);
            lvList.push([p, hit[0]]);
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
            tmList.push([p, tmCode]);
          }
        }
        if ((p.eg || []).includes(Number(mid))) {
          if (!isCosmForm || !seenEgg.has(p.d)) {
            seenEgg.add(p.d);
            eggList.push(p);
          }
        }
      }
      // Sort Level-Up learners by level ascending (Evo first, then Lv 1, 5, 10...), then Dex #
      lvList.sort((a, b) => a[1] - b[1] || a[0].d - b[0].d || a[0].i - b[0].i);
      pack = { lv: lvList, tm: tmList, egg: eggList };
      _MOVE_LEARNERS_CACHE[mid] = pack;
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

    const learners = [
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
        `<div class="gm-comp-toolbar flex items-center justify-between gap-2 flex-wrap shrink-0">` +
        `<div class="gm-seg-bar" role="tablist">${tabBtns}</div>` +
        `<input type="search" class="gm-search-inp" placeholder="Filter Pokémon…" oninput="_gmFilterList(this)" aria-label="Filter compatible Pokémon">` +
        `</div>` +
        `<div class="sc-shell gm-list-shell gm-list-clean"><div class="gm-mon-grid gm-list-scroll sc-mask-y">${firstTiles(learners, defTab)}<div class="gm-empty-state" hidden>No matching Pokémon found.</div></div></div>` +
        `</div>`
      : `<div class="gm-empty-box py-4 px-3.5 rounded-[10px] [border:1px_dashed_#cbd5e1] bg-slate-50 text-[12.5px] text-slate-500 text-center">Signature / Tutor-only move  -  not learned via standard Level-Up, TM, or Egg.</div>`;

    const body =
      `<div class="gm-comp-card gm-mv-hero">` +
      `<div class="gm-mv-head flex items-center justify-between gap-2.5 flex-wrap pb-[9px] [border-bottom:1px_solid_#e2e8f0]">` +
      `<div class="gm-mv-badges inline-flex items-center gap-1.5 flex-wrap">${tpill(tp)} ${catImg(cat)}${tmBadge}</div>` +
      `<div class="gm-mv-stats-inline">` +
      `<span class="gm-stat-chip inline-flex items-baseline gap-[5px] py-[3px] px-[9px] rounded-[7px] bg-white [border:1px_solid_#cbd5e1] text-[11px] leading-[1.25]"><span>Power</span><b>${bpStr}</b></span>` +
      `<span class="gm-stat-chip inline-flex items-baseline gap-[5px] py-[3px] px-[9px] rounded-[7px] bg-white [border:1px_solid_#cbd5e1] text-[11px] leading-[1.25]"><span>Acc</span><b>${accStr}</b></span>` +
      `<span class="gm-stat-chip inline-flex items-baseline gap-[5px] py-[3px] px-[9px] rounded-[7px] bg-white [border:1px_solid_#cbd5e1] text-[11px] leading-[1.25]"><span>PP</span><b>${ppStr}</b></span>` +
      `</div></div>` +
      `<p class="gm-effect-txt">${esc(desc || 'No in-game move description found.')}</p>` +
      `</div>${learnersSec}`;
    const tmAnc = tmLbl ? resolveTmAnchor(tmLbl) || 'app-tms' : '';
    const mvFootHtml = tmLbl
      ? `<div class="gm-modal-foot"><span class="trm-foot-hint inline-flex items-center gap-1.5 min-w-0"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bulb"/></svg><span>Taught via ${esc(tmLbl)}  -  click any Pokémon to inspect full learnset</span></span><div class="gm-foot-acts inline-flex items-center gap-1.5 shrink-0 ml-auto"><button type="button" class="gm-walk-btn" onclick="jumpToGuideAnchor('${esc(tmAnc)}')" title="Jump to ${esc(tmLbl)} in TM &amp; HM Directory"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>${esc(tmLbl)} Location</span><span class="gm-walk-arr" aria-hidden="true">→</span></button></div></div>`
      : '';
    _showGuideModal('MOVE COMPENDIUM', nm, body, { t: 'move', m: Number(mid) }, 'move', restoreScroll, '', mvFootHtml);
    bindTileGrid(learners);
  }

  function openAbilityModal(abKey, restoreScroll, _sprTried) {
    if (!coreReady || !dexIdxReady || (!isSpritePackReady() && !_sprTried)) {
      prepareModal(
        () => {
          openAbilityModal(abKey, restoreScroll, true);
        },
        { sprites: true, indexOnly: true },
      );
      return;
    }
    const ak = String(abKey || '')
      .toLowerCase()
      .replaceAll(/[^a-z0-9]/g, '');
    const rec = ABILITIES_DB[ak];
    if (!rec) {
      return;
    }
    const [nm, desc] = rec;
    let bearers = _AB_BEARERS_CACHE[ak];
    if (!bearers) {
      const seenSp = new Set();
      bearers = [];
      for (const p of DEX_IDX) {
        const abs = p.ab || [];
        const idx = abs.findIndex((a) => a?.toLowerCase().replaceAll(/[^a-z0-9]/g, '') === ak);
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
    const tiles = bearers.map(([p, isHa]) => ({
      p,
      tab: isHa ? 'ha' : 'std',
      badge: isHa
        ? '<span class="gm-ha-tag shrink-0 text-[9px] font-black py-px px-[5px] rounded-[5px] bg-[#ede9fe] text-[#6d28d9] [border:1px_solid_#c4b5fd]">HA</span>'
        : '',
    }));
    const abLeft = showFilterTabs
      ? `<div class="gm-seg-bar" role="tablist">` +
        `<button type="button" class="gm-seg-btn active" role="tab" aria-selected="true" onclick="_gmSwitchCompTab(this,'all')">All <span>${bearers.length}</span></button>` +
        `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'std')">Standard <span>${stdCnt}</span></button>` +
        `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'ha')">Hidden <span>${haCnt}</span></button>` +
        `</div>`
      : `<div class="gm-sec-ttl">🧬 Pokémon with ${esc(nm)} <span class="gm-sec-cnt inline-flex items-center justify-center min-w-5 h-4.5 py-0 px-1.5 rounded-full text-[10px] font-black bg-slate-200 text-slate-700 tabular-nums">${bearers.length}</span></div>`;
    const listSec =
      bearers.length > 0
        ? `<div class="gm-comp-sec" data-active-tab="all">` +
          `<div class="gm-comp-toolbar flex items-center justify-between gap-2 flex-wrap shrink-0">${abLeft}${
            bearers.length >= 6
              ? `<input type="search" class="gm-search-inp" placeholder="Filter Pokémon…" oninput="_gmFilterList(this)" aria-label="Filter Pokémon with ability">`
              : ''
          }</div>` +
          `<div class="sc-shell gm-list-shell gm-list-clean"><div class="gm-mon-grid gm-list-scroll sc-mask-y">${firstTiles(tiles, 'all')}<div class="gm-empty-state" hidden>No matching Pokémon found.</div></div></div>` +
          `</div>`
        : `<div class="gm-empty-box py-4 px-3.5 rounded-[10px] [border:1px_dashed_#cbd5e1] bg-slate-50 text-[12.5px] text-slate-500 text-center">No Pokémon currently carry this Ability.</div>`;
    const body =
      `<div class="gm-comp-card gm-ab-hero">` +
      `<p class="gm-effect-txt">${esc(desc || 'Pokémon Ability.')}</p></div>${listSec}`;
    _showGuideModal('ABILITY DIRECTORY', nm, body, { t: 'ab', k: ak }, 'ab', restoreScroll);
    bindTileGrid(tiles);
  }

  // Global Click Delegation: click ANY Pokémon, Trainer Mon, Item, Move, or Ability anywhere in the guide!
  document.addEventListener('click', (e) => {
    const encounter = e.target.closest('[data-static-id]');
    if (encounter && !e.target.closest('[data-move-link],[data-ab-link],[data-item-link]')) {
      const { staticId, level, zone } = encounter.dataset;
      openStaticEncounterModal(Number(staticId), { lv: Number(level), zone });
      return;
    }
    if (
      e.target.closest(
        'a[href], button:not([data-trainer-link]):not([data-move-link]):not([data-item-link]):not([data-ab-link]):not([data-dex]):not([data-trmon]):not([data-guide-jump]):not([data-gift-id]):not([data-party-idx]):not([data-where-map]), input, select, summary, label.trk-pill-lbl, label.trk-obj-lbl',
      )
    ) {
      return;
    }
    const mvEl = e.target.closest('[data-move-link]');
    if (mvEl && Number(mvEl.dataset.moveLink) > 0) {
      e.stopPropagation();
      openMoveModal(Number(mvEl.dataset.moveLink));
      return;
    }
    const itEl = e.target.closest('[data-item-link]');
    if (itEl?.dataset?.itemLink) {
      e.stopPropagation();
      openItemModal(itEl.dataset.itemLink);
      return;
    }
    const abEl = e.target.closest('[data-ab-link]');
    if (abEl?.dataset?.abLink) {
      e.stopPropagation();
      openAbilityModal(abEl.dataset.abLink);
      return;
    }
    const jumpEl = e.target.closest('[data-guide-jump]');
    if (jumpEl?.dataset?.guideJump) {
      e.stopPropagation();
      if (jumpEl.closest('#gm-foot') && document.querySelector('#atlas-modal[open]')) {
        closeAtlasZoom({ animate: false });
      }
      jumpToGuideAnchor(jumpEl.dataset.guideJump);
      return;
    }
    const whereEl = e.target.closest('[data-where-map]');
    if (whereEl?.dataset?.whereMap) {
      e.stopPropagation();
      e.preventDefault();
      const target = parseWhereMapAttr(whereEl.dataset.whereMap);
      if (target && whereEl.dataset.grotto != null) {
        openAtlasZoomByZid(target.zid, '', Number(whereEl.dataset.grotto));
      } else if (target) {
        openWhereMapTarget(target, { openInteriorMap, openAtlasZoomByZid });
      }
      return;
    }
    const trLinkEl = e.target.closest('[data-trainer-link]');
    if (trLinkEl?.dataset?.trainerLink) {
      e.stopPropagation();
      let tidToOpen = trLinkEl.dataset.trainerLink;
      if (trLinkEl.dataset.trChal && document.documentElement.dataset.diff === 'challenge') {
        tidToOpen = trLinkEl.dataset.trChal;
      } else if (trLinkEl.dataset.trSv) {
        const svParts = trLinkEl.dataset.trSv.split(',');
        const svIdx = ['snivy', 'tepig', 'oshawott'].indexOf(document.documentElement.dataset.starter || '');
        if (svIdx !== -1 && svParts[svIdx]) {
          tidToOpen = svParts[svIdx];
        }
      }
      openTrainerModal(tidToOpen, trLinkEl.dataset.trHi || '', undefined, false, trLinkEl.dataset.cardMode);
      return;
    }
    const trEl = e.target.closest('[data-trmon]');
    if (trEl?.dataset?.trmon) {
      if (!trMonsReady) {
        openDexModal(0, trEl.dataset.trmon);
        return;
      }
      const tm = getTrainerMons()[trEl.dataset.trmon];
      if (tm) {
        e.stopPropagation();
        openDexModal(tm.i, trEl.dataset.trmon, undefined, undefined, false, trEl.dataset.cardMode);
        return;
      }
    }
    const giftEl = e.target.closest('[data-gift-id]');
    if (giftEl?.dataset?.giftId && typeof window.ucOpenGiftDetails === 'function') {
      e.stopPropagation();
      window.ucOpenGiftDetails(giftEl.dataset.giftId);
      return;
    }
    const partyEl = e.target.closest('[data-party-idx]');
    if (partyEl?.dataset.partyIdx != null && typeof window.pfOpenPartyMonDetails === 'function') {
      e.stopPropagation();
      window.pfOpenPartyMonDetails(Number(partyEl.dataset.partyIdx));
      return;
    }
    // Appendix E legend / static / gift cards → encounter moveset modal (like trainer Pokémon)
    const legCard = e.target.closest('.leg-dex-card[data-dex]');
    if (legCard && Number(legCard.dataset.dex) > 0) {
      if (e.target.closest('input, label.trk-pill-lbl, a[href], [data-move-link], [data-item-link], [data-ab-link]')) {
        return;
      }
      e.stopPropagation();
      openStaticFromLegCard(legCard);
      return;
    }
    const hero = e.target.closest('.gp-hero[data-encounter-level]');
    if (hero && hero.dataset.encounterKind !== 'trade') {
      const page = hero.closest('.gift-page');
      const gift = hero.dataset.encounterKind === 'gift';
      openStaticEncounterModal(Number(hero.dataset.dex), {
        lv: Number(hero.dataset.encounterLevel),
        zone: page.querySelector('.gp-claim-v, .gp-claim-row [data-where-map]')?.textContent,
        cat: gift ? 'Gift Pokémon' : 'Static Encounter',
        title: gift ? 'Gift Pokémon' : 'Static Encounter',
        guideGift: gift,
        shiny: !!hero.querySelector('[data-mon-shiny]'),
      });
      return;
    }
    // In-game trade receive side → fixed nature / IVs / ability / held / moves at trade level
    const tradeRecv = e.target.closest(
      '.trc-recv[data-dex], .tr-get[data-dex], .gift-page.is-trade .gp-hero[data-dex][data-trade-lv], [data-dex][data-trade-lv]',
    );
    if (tradeRecv && Number(tradeRecv.dataset.dex) > 0) {
      if (
        e.target.closest(
          'input, label.trk-pill-lbl, a[href], [data-move-link], [data-item-link], [data-ab-link], [data-where-map]',
        )
      ) {
        return;
      }
      e.stopPropagation();
      openTradeMonFromEl(tradeRecv);
      return;
    }
    // Compact walkthrough / appendix / full-page trade receive sides (no data-trade-lv yet).
    const tradeCardRecv = e.target.closest(
      '.trc-card .trc-recv[data-dex], .tr-card .tr-get[data-dex], .gift-page.is-trade .gp-hero[data-dex]',
    );
    if (
      tradeCardRecv &&
      Number(tradeCardRecv.dataset.dex) > 0 &&
      (tradeCardRecv.classList.contains('trc-recv') ||
        tradeCardRecv.classList.contains('tr-get') ||
        tradeCardRecv.querySelector('.gp-lv-pill'))
    ) {
      if (
        e.target.closest(
          'input, label.trk-pill-lbl, a[href], [data-move-link], [data-item-link], [data-ab-link], [data-where-map]',
        )
      ) {
        return;
      }
      e.stopPropagation();
      openTradeMonFromEl(tradeCardRecv);
      return;
    }
    const dexEl = e.target.closest('[data-dex]');
    if (dexEl && Number(dexEl.dataset.dex) > 0) {
      e.stopPropagation();
      const shiny = !!dexEl.querySelector('.gp-mega-spr[data-mon-shiny], .gp-evo-spr[data-mon-shiny]');
      openDexModal(Number(dexEl.dataset.dex), '', undefined, null, false, undefined, shiny);
      return;
    }
  });
  document.addEventListener('keydown', (e) => {
    if (e.defaultPrevented || (e.key !== 'Enter' && e.key !== ' ')) {
      return;
    }
    if (e.target instanceof SVGElement && 'keyboardAction' in e.target.dataset) {
      e.preventDefault();
      e.target.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
      return;
    }
    if (e.target instanceof HTMLElement && 'keyboardAction' in e.target.dataset) {
      e.preventDefault();
      e.target.click();
      return;
    }
    const actEl = e.target?.closest
      ? e.target.closest(
          '[role="button"][data-trainer-link], [role="button"][data-move-link], [role="button"][data-item-link], [role="button"][data-ab-link], [role="button"][data-gift-id], [role="button"][data-party-idx], [role="button"][data-where-map]',
        )
      : null;
    if (actEl) {
      e.preventDefault();
      actEl.click();
    }
  });

  // Completion & Catch Tracker (localStorage Persisted + Live Dashboard Modal)
  // =========================================================================
  const TRK_STORE_KEY = 'bb2_redux_tracker_v1';
  const TRK_HIDE_KEY = 'bb2_redux_tracker_hide_v1';

  function applyTrkToEl(cb, on) {
    cb.checked = on;
    const lbl = cb.closest('label.trk-pill-lbl');
    if (lbl) {
      lbl.classList.toggle('trk-done', on);
    }
    const wrap = cb.closest(
      '.ak-row, .enc-chip, .dex-card, .grotto-card, .tr-card, .leg-card, .trc-card, .ki-card, .gift-page, .boss-spread, .rt-card, .mb-card, .sd-card, .mode-block, .trm-hero, .chk-list li, .data-tbl tbody tr',
    );
    if (wrap) {
      wrap.classList.toggle('trk-done', on);
    }
    if (cb.dataset.mp) {
      const [z, pi] = cb.dataset.mp.split(':');
      const card = document.getElementById(`zone-${z}`);
      if (card) {
        card.querySelectorAll(`.atlas-pin[data-pi="${pi}"]`).forEach((p) => p.classList.toggle('collected', on));
      }
      const mb = document.querySelector('#atlas-modal-body');
      if (mb && mb.dataset.zid === z) {
        mb.querySelectorAll(`.atlas-pin[data-pi="${pi}"]`).forEach((p) => p.classList.toggle('collected', on));
      }
    }
  }

  function syncTrkKey(key) {
    const on = isTrk(key);
    document.querySelectorAll(`.trk-cb[data-trk="${CSS.escape(key)}"]`).forEach((cb) => {
      applyTrkToEl(cb, on);
    });
  }

  // Cache total counts for each tracker category once on page init (precomputed across ALL lazy sections!)
  const TRK_TOTALS = {};
  const trackedSpecies = new Map();
  function computeTrkTotals() {
    Object.assign(TRK_TOTALS, TRK_TOTALS_INIT);
    for (const entry of DEX_IDX) {
      if (!entry.m && !entry.nt) {
        trackedSpecies.set(entry.i, entry.d);
      }
    }
    TRK_TOTALS.dexSpecies = new Set(trackedSpecies.values()).size;
    TRK_TOTALS.dexForms = trackedSpecies.size;
  }

  function getTrkStats() {
    const done = { mp: 0, ki: 0, tm: 0, gr: 0, gift: 0, trade: 0, leg: 0, boss: 0, obj: 0, tr: 0 };
    const caughtSp = new Set();
    let caughtForms = 0;
    Object.keys(TRK).forEach((k) => {
      if (!TRK[k]) {
        return;
      }
      const pref = k.split(':')[0];
      if (pref === 'mon') {
        const pidx = Number(k.slice(4));
        if (trackedSpecies.has(pidx)) {
          caughtForms++;
          caughtSp.add(trackedSpecies.get(pidx));
        }
      } else if (pref in done) {
        done[pref]++;
      }
    });
    const guideTotal =
      TRK_TOTALS.mp +
      TRK_TOTALS.ki +
      TRK_TOTALS.tm +
      TRK_TOTALS.gr +
      TRK_TOTALS.gift +
      TRK_TOTALS.trade +
      TRK_TOTALS.leg +
      TRK_TOTALS.boss +
      TRK_TOTALS.obj +
      (TRK_TOTALS.tr || 0) +
      TRK_TOTALS.dexSpecies;
    const guideDone =
      done.mp +
      done.ki +
      done.tm +
      done.gr +
      done.gift +
      done.trade +
      done.leg +
      done.boss +
      done.obj +
      done.tr +
      caughtSp.size;
    return { done, caughtSpecies: caughtSp.size, caughtForms, guideDone, guideTotal };
  }

  function syncBadgeBars() {
    document.querySelectorAll('.badge-obtain-bar[data-badge-boss]').forEach((bar) => {
      const on = Boolean(TRK['boss:' + bar.dataset.badgeBoss]);
      bar.classList.toggle('is-earned', on);
      const btn = bar.querySelector('.bo-claim-btn');
      if (btn) {
        btn.textContent = on ? '✓ Obtained' : 'Mark Obtained';
      }
    });
  }
  function toggleBossBadge(slug) {
    const key = `boss:${slug}`;
    if (TRK[key]) {
      delete TRK[key];
    } else {
      TRK[key] = 1;
      globalThis.dispatchEvent(new Event('guide:milestone'));
    }
    saveTrk();
    syncTrkKey(key);
    updateTrackerBtn();
  }
  function _trackerBtnHtml(pct) {
    // Colour comes from .tracker-btn (never force emerald  -  green-on-green on the green fill)
    return `${_trkUiIc('check')}<span>${pct}%</span>`;
  }

  function updateTrackerBtn() {
    const btn = document.querySelector('#tracker-btn');
    if (!btn) {
      return;
    }
    document.querySelectorAll('.j-step[data-boss]').forEach((el) => {
      el.classList.toggle('cleared', Boolean(TRK['boss:' + el.dataset.boss]));
    });
    syncBadgeBars();
    if (!dexIdxReady) {
      const saved = getSavedTrkPct();
      if (saved !== '0') {
        btn.innerHTML = _trackerBtnHtml(saved);
        appState.trackerPct = saved;
        return;
      }
    }
    const st = getTrkStats();
    const pct = st.guideTotal > 0 ? Math.round((st.guideDone / st.guideTotal) * 1000) / 10 : 0;
    saveTrkPct(pct);
    appState.trackerPct = String(pct);
    btn.innerHTML = _trackerBtnHtml(pct);
    btn.setAttribute('aria-label', `Completion tracker, ${pct}% complete`);
    btn.title = `Completion Tracker: ${st.guideDone.toLocaleString()} / ${st.guideTotal.toLocaleString()} (${pct}%)  -  Click for Dashboard`;
  }

  function _trkUiIc(name, tone) {
    return `<svg class="ui-ic${tone ? ` ${tone}` : ''}" aria-hidden="true"><use href="#ic-${name}"/></svg>`;
  }

  function _trkHideBtnHtml(on) {
    return on ? `${_trkUiIc('check')} Hiding Completed` : `${_trkUiIc('eye')} Hide Completed`;
  }

  function setTrkHideDone(on, notify) {
    document.documentElement.classList.toggle('trk-hide-done', on);
    try {
      localStorage.setItem(TRK_HIDE_KEY, on ? '1' : '0');
    } catch {}
    document.querySelectorAll('.trk-hide-btn').forEach((btn) => {
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      btn.innerHTML = _trkHideBtnHtml(on);
    });
    if (notify) {
      showGuideToast(on ? 'Completed checklist items hidden.' : 'Showing all checklist items.', 'info');
    }
  }

  function openTrackerModal(preserveScroll) {
    if (!dexIdxReady) {
      prepareModal(
        () => {
          openTrackerModal(preserveScroll);
        },
        { indexOnly: true },
      );
      return;
    }
    if ((!TRK_TOTALS.dexSpecies || !TRK_TOTALS.dexForms) && DEX_IDX.length > 0) {
      computeTrkTotals();
    }
    const st = getTrkStats();
    const pct = st.guideTotal > 0 ? Math.round((st.guideDone / st.guideTotal) * 1000) / 10 : 0;
    const hideOn = document.documentElement.classList.contains('trk-hide-done');
    const pb =
      window.BB2Profile && typeof window.BB2Profile.getProgressBreakdown === 'function'
        ? window.BB2Profile.getProgressBreakdown()
        : null;
    const dexSub =
      pb && pb.seenCount > 0
        ? `${pb.seenCount.toLocaleString()} species seen · ${st.caughtForms.toLocaleString()}/${TRK_TOTALS.dexForms.toLocaleString()} Forms · Auto-synced`
        : `${st.caughtForms.toLocaleString()}/${TRK_TOTALS.dexForms.toLocaleString()} Forms tracked · Auto-synced w/ Wild &amp; Legendaries`;
    const cats = [
      [
        '📖 National Pokédex Caught',
        st.caughtSpecies,
        TRK_TOTALS.dexSpecies,
        dexSub,
        "closeGuideModal();setGuideView('dex')",
        '',
      ],
      [
        '🗺 Overworld Map Pickups &amp; Hidden',
        st.done.mp,
        TRK_TOTALS.mp,
        'Map items, Dowsing spots, HM pickups, Static &amp; Grottos',
        "closeGuideModal({ animate: false });scrollToMapTarget('ch-1')",
        '',
      ],
      [
        '🎒 Key Treasures &amp; Mega Stones',
        st.done.ki,
        TRK_TOTALS.ki,
        'Highlighted chapter checklist pickups &amp; Mega Stones',
        "closeGuideModal({ animate: false });scrollToMapTarget('ch-1')",
        '',
      ],
      [
        '💿 TMs Collected (TM01–TM199)',
        st.done.tm,
        TRK_TOTALS.tm,
        'All 199 reusable Technical Machines across Unova &amp; Johto',
        "closeGuideModal({ animate: false });scrollToMapTarget('app-tms')",
        '',
      ],
      [
        '🌿 Hidden Grottos Discovered',
        st.done.gr,
        TRK_TOTALS.gr,
        'All 20 Unova Hidden Grottos (Hidden Abilities)',
        "closeGuideModal({ animate: false });scrollToMapTarget('app-grottos')",
        '',
      ],
      [
        '🎁 Spotlight Gift Pokémon',
        st.done.gift,
        TRK_TOTALS.gift,
        'Major story &amp; postgame Gift Pokémon spotlights',
        "closeGuideModal({ animate: false });scrollToMapTarget('ch-1')",
        '',
      ],
      [
        '🤝 In-Game Trades Completed',
        st.done.trade,
        TRK_TOTALS.trade,
        '11 Overworld Milestone + 24 Xtransceiver Trades',
        "closeGuideModal({ animate: false });scrollToMapTarget('app-trades')",
        '',
      ],
      [
        '⭐ Static Legendaries &amp; Gifts',
        st.done.leg,
        TRK_TOTALS.leg,
        'Unova, Ultra Space, Johto, Mt. Silver &amp; Gift Eggs',
        "closeGuideModal({ animate: false });scrollToMapTarget('app-legends')",
        '',
      ],
      [
        '🏆 Milestone Bosses Defeated',
        st.done.boss,
        TRK_TOTALS.boss,
        '16 Gym Leaders, 8 Elite Four, Champions &amp; Red',
        "closeGuideModal({ animate: false });scrollToMapTarget('ch-1')",
        '',
      ],
      [
        '🧭 Chapter Walkthrough Objectives',
        st.done.obj,
        TRK_TOTALS.obj,
        'Story progression milestones across Chapters 1–9',
        "closeGuideModal({ animate: false });scrollToMapTarget('ch-1')",
        '',
      ],
    ];
    if (pb) {
      cats.push(
        [
          '✨ Shiny Pokémon',
          pb.shinyCount,
          pb.shinyTotal,
          'Dex shiny-seen + Party &amp; 40 PC Boxes · Click for Shiny Hunt',
          "closeGuideModal();setGuideView('profile','shiny')",
          'is-gold',
        ],
        [
          '🔄 Alternate Forms',
          pb.altFormsCount,
          pb.altFormsTotal,
          'Regional variants, Mega/G-Max Stones &amp; tracked forms',
          "closeGuideModal();setGuideView('dex')",
          'is-purple',
        ],
        [
          '⚔ Trainers Defeated',
          pb.trainersDone,
          pb.trainersTotal,
          'All route, gym, story &amp; boss trainers (manual + 3DS LiveSync / .sav)',
          "closeGuideModal({ animate: false });scrollToMapTarget('ch-1')",
          'is-blue',
        ],
        [
          '🌍 Wild Zones Completed',
          pb.zonesDone,
          pb.zonesTotal,
          'All local wild species caught · Click for Best Missing Zones',
          "closeGuideModal();setGuideView('profile','tools')",
          'is-purple',
        ],
      );
    }
    const cardsHtml = cats
      .map(([lbl, d, tot, sub, onclk, cls]) => {
        const p = tot > 0 ? Math.min(100, Math.round((d / tot) * 1000) / 10) : 0;
        return (
          `<div class="trk-cat-card flex flex-col min-w-0 [border:1px_solid_#cbd5e1] rounded-[9px] py-1.5 px-2.5 [background:linear-gradient(180deg,_#ffffff_0%,_#f8fafc_100%)] cursor-pointer [box-shadow:0_1px_2px_rgba(15,23,42,.04)] [transition:border-color_.15s,_transform_.14s,_box-shadow_.15s]" onclick="${onclk}">` +
          `<div class="trk-cat-top flex justify-between items-baseline gap-1.5 text-[11.5px] font-extrabold text-slate-900"><span>${lbl}</span><span class="trk-cat-cnt text-[10.5px] font-black text-emerald-700 whitespace-nowrap shrink-0 tabular-nums">${d.toLocaleString()} / ${tot.toLocaleString()} (${p}%)</span></div>` +
          `<div class="trk-cat-bar"><div class="trk-cat-fill${cls ? ` ${cls}` : ''}" style="width:${p}%"></div></div>` +
          `<div class="trk-cat-sub text-[10px] text-slate-500 mt-[3px] leading-[1.28] whitespace-nowrap overflow-hidden text-ellipsis">${sub}</div></div>`
        );
      })
      .join('');
    const unovaBadges = GYM_BADGES.filter((b) => b.region === 'Unova');
    const johtoBadges = GYM_BADGES.filter((b) => b.region === 'Johto');
    const _isBadgeEarned = (b, idx) => {
      if (TRK[`boss:${b.boss}`]) {
        return true;
      }
      if (!pb) {
        return false;
      }
      return b.region === 'Unova' ? Boolean(pb.unovaBadgeMask & (1 << idx)) : Boolean(pb.johtoBadgeMask & (1 << idx));
    };
    const earnedBadges =
      unovaBadges.filter((b, i) => _isBadgeEarned(b, i)).length +
      johtoBadges.filter((b, i) => _isBadgeEarned(b, i)).length;
    const _renderBadgeSlot = (b, idx) => {
      const earned = _isBadgeEarned(b, idx);
      return (
        `<button type="button" class="tbc-slot${earned ? ' earned' : ''}" onclick="closeGuideModal({ animate: false });scrollToMapTarget('boss-${b.boss}')" title="${esc(b.name)}  -  ${esc(b.leader)} (${esc(b.gym)})${earned ? ' · Obtained' : ' · Click to jump'}">` +
        `<i class="gb-art gb-art-case gb-bg-${b.slug}" role="img" aria-label="${esc(b.name)}"></i>` +
        `<span class="tbc-nm text-[10px] font-extrabold leading-[1.15] text-slate-900 whitespace-nowrap overflow-hidden text-ellipsis max-w-full">${esc(b.name.replace(' Badge', ''))}</span>` +
        `<span class="tbc-ldr">${esc(b.leader)}</span>` +
        `</button>`
      );
    };
    const badgeCaseHtml =
      `<div class="trk-badge-case [margin:0_0_8px] py-2 px-[11px] rounded-[10px] bg-slate-50 [border:1px_solid_#cbd5e1]">` +
      `<div class="tbc-hdr"><b>🏅 16-Badge Case</b><span>${earnedBadges} / 16 Obtained</span></div>` +
      `<div class="tbc-reg-lbl text-[9px] font-black uppercase tracking-[.08em] text-slate-500 [margin:4px_0_3px]">Unova League Badges (8)</div><div class="tbc-grid grid grid-cols-[repeat(8,_minmax(0,_1fr))] gap-[5px]">${unovaBadges.map(_renderBadgeSlot).join('')}</div>` +
      `<div class="tbc-reg-lbl text-[9px] font-black uppercase tracking-[.08em] text-slate-500 [margin:4px_0_3px]">Johto League Badges (8)</div><div class="tbc-grid grid grid-cols-[repeat(8,_minmax(0,_1fr))] gap-[5px]">${johtoBadges.map(_renderBadgeSlot).join('')}</div>` +
      `</div>`;
    const _renderBkRow = (lbl, got, tot, cls) => {
      const bp = tot > 0 ? Math.min(100, Math.round((got / tot) * 100)) : 0;
      return (
        `<div class="trk-bk-row flex flex-col gap-0.5"><div class="trk-bk-top"><span>${esc(lbl)}</span><span>${got.toLocaleString()} / ${tot.toLocaleString()}</span></div>` +
        `<div class="trk-bk-bar h-[5px] bg-slate-200 rounded-full overflow-hidden"><div class="trk-bk-fill${cls ? ` ${cls}` : ''}" style="width:${bp}%"></div></div></div>`
      );
    };
    const breakdownHtml = pb
      ? `<div class="trk-dex-break grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2.5 mb-0">` +
        `<div class="trk-bk-card">` +
        `<div class="trk-bk-hdr flex items-center justify-between gap-2 flex-nowrap mb-[7px] pb-1.5 [border-bottom:1px_solid_#e2e8f0]"><b>🌍 Pokédex by Gen</b>` +
        `<button type="button" class="gm-walk-btn is-sm is-sec" onclick="closeGuideModal();setGuideView('dex')"><svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-pokeball"/></svg><span>Pokédex</span><span class="gm-walk-arr" aria-hidden="true">→</span></button></div>` +
        `<div class="trk-bk-list">${pb.gens.map((g) => _renderBkRow(g.lbl, g.got, g.tot, '')).join('')}</div>` +
        `</div>` +
        `<div class="trk-bk-card">` +
        `<div class="trk-bk-hdr flex items-center justify-between gap-2 flex-nowrap mb-[7px] pb-1.5 [border-bottom:1px_solid_#e2e8f0]"><b>✨ Special Forms</b>` +
        `<span class="trk-bk-pill text-[10px] font-extrabold text-emerald-700 py-0.5 px-[7px] rounded-full [background:rgba(16,185,129,.12)] tabular-nums whitespace-nowrap shrink-0">${pb.altFormsCount} / ${pb.altFormsTotal} Forms</span></div>` +
        `<div class="trk-bk-list">${pb.special.map((s) => _renderBkRow(s.lbl, s.got, s.tot, s.cls)).join('')}</div>` +
        `<div class="trk-bk-subhdr text-[9px] font-black uppercase tracking-[.07em] text-slate-500 [margin:8px_0_5px] pt-[7px] [border-top:1px_solid_#e2e8f0]">Alternate Forms (Regional · Mega &amp; G-Max Stones · Other)</div>` +
        `<div class="trk-bk-list">${pb.altCats.map((a) => _renderBkRow(a.lbl, a.got, a.tot, 'is-purple')).join('')}</div>` +
        `<div class="trk-bk-foot"><span>🎒 Unique Items Owned: <b>${pb.uniqueItemsOwned.toLocaleString()}</b></span><span>👁 Species Seen: <b>${pb.seenCount.toLocaleString()}</b></span></div>` +
        `</div>` +
        `</div>`
      : '';
    const syncEyebrow =
      pb?.source === 'livesync'
        ? `📡 Synced via 3DS LiveSync${pb.trainer ? ` · ${esc(pb.trainer)}` : ''}`
        : pb?.source === 'save'
          ? `💾 Synced from Save File${pb.trainer ? ' · ' + esc(pb.trainer) : ''}`
          : 'Saved Automatically in Browser localStorage';
    const syncBtnLbl =
      pb?.source === 'save' || pb?.source === 'livesync' ? '📡 Manage Sync' : '📡 3DS LiveSync / .sav →';
    const topBannerHtml =
      `<div class="trk-dash-top">` +
      `<div class="trk-dash-hdr"><div><div class="trk-dash-meta"><span class="trk-dash-eyebrow">${syncEyebrow}</span>` +
      `<button type="button" class="trk-sync-pill" onclick="closeGuideModal();setGuideView('profile','sync')">${syncBtnLbl}</button></div>` +
      `<div class="trk-dash-title">Overall 100% Completion Progress</div></div>` +
      `<div class="trk-dash-pct">${pct}% <span class="trk-dash-pct-sub">(${st.guideDone.toLocaleString()} / ${st.guideTotal.toLocaleString()})</span></div></div>` +
      `<div class="trk-bar"><div class="trk-bar-fill" style="width:${pct}%"></div></div></div>`;
    const navHtml = breakdownHtml
      ? `<div class="gm-seg-bar" role="tablist" aria-label="Progress Views">` +
        `<button type="button" class="gm-seg-btn active" role="tab" aria-selected="true" onclick="_gmSwitchTrkTab(this,'overview')">Overview</button>` +
        `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchTrkTab(this,'dex')">Dex Breakdown</button>` +
        `</div>`
      : '';
    const body =
      `${topBannerHtml}<div class="trk-tab-pane active" data-trk-pane="overview">${
        badgeCaseHtml
      }<div class="trk-cat-grid">${cardsHtml}</div>` +
      `</div>${breakdownHtml ? `<div class="trk-tab-pane" data-trk-pane="dex">${breakdownHtml}</div>` : ''}`;
    const footHtml =
      `<div class="trk-actions flex gap-2.5 flex-wrap items-center justify-between [border-top:1px_solid_#e2e8f0] pt-3.5 min-h-12.5" id="trk-actions-bar">` +
      `<button type="button" class="trk-act-btn trk-hide-btn${hideOn ? ' active' : ''}" aria-pressed="${hideOn ? 'true' : 'false'}" onclick="setTrkHideDone(!document.documentElement.classList.contains('trk-hide-done'), true)">${_trkHideBtnHtml(hideOn)}</button>` +
      `<div class="trk-actions-grp trk-actions-main">` +
      `<button type="button" class="trk-act-btn" onclick="exportTrkJson()">${_trkUiIc('install')} Export JSON</button>` +
      `<button type="button" class="trk-act-btn" onclick="importTrkJson()">${_trkUiIc('save')} Import JSON</button>` +
      `<button type="button" class="trk-act-btn danger" id="trk-reset-ask-btn" onclick="askResetAllTrk()">${_trkUiIc('trash')} Reset</button>` +
      `</div>` +
      `<div class="trk-actions-grp trk-actions-confirm" id="trk-reset-confirm" role="alertdialog" aria-label="Confirm reset all progress">` +
      `<span class="trk-confirm-txt text-[12px] font-extrabold text-[#b91c1c]">${_trkUiIc('warn', 'ui-ic-amber')} Reset all progress?</span>` +
      `<button type="button" class="trk-act-btn danger" onclick="confirmResetAllTrk()">${_trkUiIc('check')} Yes, Reset Everything</button>` +
      `<button type="button" class="trk-act-btn" onclick="cancelResetAllTrk()">Cancel</button>` +
      `</div></div>`;
    const prevScroll = preserveScroll ? document.querySelector('#gm-body')?.scrollTop || 0 : null;
    _showGuideModal('CATCH TRACKER', 'Progress Dashboard', body, null, 'tracker', prevScroll, navHtml, footHtml);
  }
  function _gmSwitchTrkTab(btn, pane) {
    const bar = btn.closest('.gm-seg-bar');
    if (bar) {
      bar.querySelectorAll('.gm-seg-btn').forEach((b) => {
        const on = b === btn;
        b.classList.toggle('active', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
      });
    }
    const gmBody = document.querySelector('#gm-body');
    if (gmBody) {
      gmBody.querySelectorAll('.trk-tab-pane').forEach((p) => {
        p.classList.toggle('active', p.dataset.trkPane === pane);
      });
      gmBody.scrollTop = 0;
    }
  }

  function exportTrkJson() {
    const starter = ['snivy', 'tepig', 'oshawott'].includes(document.documentElement.dataset.starter)
      ? document.documentElement.dataset.starter
      : '';
    const txt = JSON.stringify(
      { v: 2, savedAt: new Date().toISOString(), items: TRK, giftChoices: GIFT_CHOICES, starter },
      null,
      2,
    );
    const blob = new Blob([txt], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'bb2-redux-guide-progress.json';
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => {
      URL.revokeObjectURL(url);
    }, 1000);
    showGuideToast('Progress backup exported (bb2-redux-guide-progress.json).', 'ok');
  }

  function importTrkJson() {
    const inp = document.createElement('input');
    inp.type = 'file';
    inp.accept = '.json,application/json';
    inp.onchange = () => {
      const f = inp.files && inp.files[0];
      if (!f) {
        return;
      }
      const fr = new FileReader();
      fr.onload = () => {
        try {
          const parsed = JSON.parse(typeof fr.result === 'string' ? fr.result : '{}');
          const next = parsed?.items && typeof parsed.items === 'object' ? parsed.items : parsed;
          if (!next || typeof next !== 'object') {
            throw new Error(t('error.format'));
          }
          for (const k of Object.keys(TRK)) {
            delete TRK[k];
          }
          Object.entries(next).forEach(([k, v]) => {
            if (v) {
              TRK[k] = 1;
            }
          });
          for (const k of Object.keys(GIFT_CHOICES)) {
            delete GIFT_CHOICES[k];
          }
          if (parsed?.giftChoices && typeof parsed.giftChoices === 'object') {
            Object.assign(GIFT_CHOICES, parsed.giftChoices);
          }
          saveGiftChoices();
          saveTrk();
          if (parsed && typeof parsed.starter === 'string') {
            setStarter(parsed.starter || 'none', null, true);
          }
          hydrateAllTrk();
          hydrateGiftChoices();
          if (typeof window.pfRenderAll === 'function') {
            window.pfRenderAll();
          }
          openTrackerModal();
          showGuideToast('Backup imported successfully.', 'ok');
        } catch (error) {
          showGuideToast(`Could not import progress JSON: ${error.message}`, 'err');
        }
      };
      fr.readAsText(f);
    };
    inp.click();
  }

  function askResetAllTrk() {
    const bar = document.querySelector('#trk-actions-bar');
    if (bar) {
      bar.classList.add('is-confirming');
    }
  }
  function cancelResetAllTrk() {
    const bar = document.querySelector('#trk-actions-bar');
    if (bar) {
      bar.classList.remove('is-confirming');
    }
  }
  function confirmResetAllTrk() {
    for (const k of Object.keys(TRK)) {
      delete TRK[k];
    }
    for (const k of Object.keys(GIFT_CHOICES)) {
      delete GIFT_CHOICES[k];
    }
    saveGiftChoices();
    saveTrk();
    try {
      localStorage.removeItem(TRK_STORE_KEY);
      localStorage.removeItem(GIFT_CHOICE_KEY);
    } catch {}
    if (window.BB2Profile && typeof window.BB2Profile.clearSyncedData === 'function') {
      window.BB2Profile.clearSyncedData({ silent: true, onlyIfSynced: true });
    }
    setStarter('none', null, true);
    hydrateAllTrk();
    document.querySelectorAll('.atlas-pin.collected').forEach((p) => {
      p.classList.remove('collected');
    });
    document.querySelectorAll('.gift-choice-card').forEach((c) => {
      renderGiftChoiceState(c, '');
    });
    if (typeof window.pfRenderAll === 'function') {
      window.pfRenderAll();
    }
    openTrackerModal();
    showGuideToast('All progress, caught Pokémon, and starter choices have been reset.', 'ok');
  }
  function resetAllTrk() {
    askResetAllTrk();
  }

  function syncTrkGroups(root) {
    const scope = root || document;
    let dirty = false;
    scope.querySelectorAll('.trk-cb[data-trk-group]').forEach((gcb) => {
      const gKey = gcb.dataset.trk;
      const members = (gcb.dataset.trkGroup || '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
      if (!gKey || members.length === 0) {
        return;
      }
      const doneCnt = members.filter((mk) => Boolean(TRK[mk])).length;
      const allDone = doneCnt === members.length;
      if (allDone && !TRK[gKey]) {
        TRK[gKey] = 1;
        dirty = true;
      } else if (!allDone && TRK[gKey]) {
        delete TRK[gKey];
        dirty = true;
      }
      applyTrkToEl(gcb, allDone);
      const lbl = gcb.closest('label.trk-pill-lbl');
      if (lbl) {
        lbl.title = allDone
          ? `All ${members.length} trainers defeated`
          : `${doneCnt}/${members.length} defeated  -  click to toggle all`;
      }
    });
    if (dirty) {
      saveTrk();
    }
  }
  window.syncTrkGroups = syncTrkGroups;

  document.addEventListener('change', (e) => {
    const cb = e.target;
    if (!cb?.classList?.contains('trk-cb') || !cb.dataset.trk) {
      return;
    }
    const key = String(cb.dataset.trk);
    const on = cb.checked;
    if (on && key.startsWith('boss:') && !TRK[key]) {
      globalThis.dispatchEvent(new Event('guide:milestone'));
    }
    if (on) {
      TRK[key] = 1;
    } else {
      delete TRK[key];
    }
    let touchedMon = key.startsWith('mon:');
    if (cb.dataset.trkGroup) {
      cb.dataset.trkGroup
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
        .forEach((mk) => {
          if (on) {
            TRK[mk] = 1;
          } else {
            delete TRK[mk];
          }
          syncTrkKey(mk);
        });
    }
    if (on && cb.dataset.trkAlso) {
      cb.dataset.trkAlso
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
        .forEach((ak) => {
          TRK[ak] = 1;
          syncTrkKey(ak);
          if (ak.startsWith('mon:')) {
            touchedMon = true;
          }
        });
    }
    syncTrkKey(key);
    syncTrkGroups(document);
    saveTrk();
    updateTrackerBtn();
    if (touchedMon) {
      ensureCoreLoaded().catch(() => {});
      ensureDexLoaded()
        .then(() => {
          appState.dexReady = true;
        })
        .catch(() => {});
    }
  });

  function hydrateAllTrk() {
    document.querySelectorAll('.trk-cb[data-trk]').forEach((cb) => {
      applyTrkToEl(cb, isTrk(cb.dataset.trk));
    });
    syncTrkGroups(document);
    updateTrackerBtn();
  }

  // Initialize Tracker & Volume 2 Pokédex
  computeTrkTotals();
  try {
    if (localStorage.getItem(TRK_HIDE_KEY) === '1') {
      document.documentElement.classList.add('trk-hide-done');
    }
  } catch {}
  hydrateAllTrk();

  const _STARTER_META = {
    snivy: { label: 'Snivy', spr: '495_f0' },
    tepig: { label: 'Tepig', spr: '498_f0' },
    oshawott: { label: 'Oshawott', spr: '501_f0' },
  };

  function _findViewportAnchor(selector) {
    const els = document.querySelectorAll(selector);
    const vh = window.innerHeight || 800;
    for (const el of els) {
      const r = el.getBoundingClientRect();
      if (r.bottom > 80 && r.top < vh) {
        return el;
      }
    }
    return null;
  }

  function _withZeroScrollShift(anchorEl, fn) {
    const prevTop = anchorEl ? anchorEl.getBoundingClientRect().top : null;
    fn();
    if (anchorEl && prevTop !== null) {
      const nextTop = anchorEl.getBoundingClientRect().top;
      const delta = Math.round(nextTop - prevTop);
      if (Math.abs(delta) > 0) {
        window.scrollBy({ top: delta, left: 0, behavior: 'instant' });
      }
    }
  }

  function getDiffMult() {
    const d = document.documentElement.dataset.diff;
    return d === 'challenge' ? 1 : d === 'easy' ? -1 : 0;
  }
  function setTrainerStage(tid, stage) {
    trainerProgress.set(canonicalTrainerId(Number(tid)), stage);
    applyDiffScaling(document);
    const cur = gmHistory.at(-1);
    if (cur?.t === 'tr') {
      gmHistory.pop();
      openTrainerModal(tid, cur.hi || '', 0, true);
    }
  }
  const _DIFF_ST_LBLS = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
  function applyDiffScaling(root) {
    const scope = root || document;
    const mult = getDiffMult();
    // Fast path: static HTML already ships with exact Normal-mode levels & stats!
    if (
      !trainerProgress.size &&
      mult === 0 &&
      scope !== document &&
      scope.dataset &&
      scope.dataset.diffScaled !== '1'
    ) {
      return;
    }
    if (scope !== document && scope.dataset) {
      scope.dataset.diffScaled = mult === 0 ? '0' : '1';
    } else if (scope === document) {
      document.querySelectorAll('section.chapter, section.appendix').forEach((s) => {
        if (s.dataset) {
          s.dataset.diffScaled = mult === 0 ? '0' : '1';
        }
      });
    }
    scope.querySelectorAll('[data-lv-b]').forEach((el) => {
      const b = Number.parseInt(el.dataset.lvB, 10);
      const dd = Number.parseInt(el.dataset.lvD || '0', 10);
      if (!b) {
        return;
      }
      const tid = Number(el.dataset.lvTid);
      const eff = trainerLevel(
        tid,
        b,
        dd,
        document.documentElement.dataset.diff,
        trainerProgress.get(canonicalTrainerId(tid)),
      );

      const pre = el.dataset.lvP == null ? 'Lv ' : el.dataset.lvP;
      el.textContent = pre + eff;
      el.classList.toggle('lv-boost', mult > 0 && eff > b);
      el.classList.toggle('lv-drop', mult < 0 && eff < b);
    });
    if (mult === 0 && !trMonsReady) {
      return;
    }
    if (!trMonsReady) {
      ensureTrMonsLoaded()
        .then(() => {
          applyDiffScaling(scope);
        })
        .catch(() => {});
      return;
    }
    const allMons = getTrainerMons();
    scope.querySelectorAll('[data-st-tmk]').forEach((box) => {
      const raw = allMons[box.dataset.stTmk];
      if (!raw) {
        return;
      }
      const sm = getScaledMon(raw);
      const vals = box.querySelectorAll('.ms-val, .mcb-bval');
      const lbls = box.querySelectorAll('.ms-lbl, .mcb-blbl');
      const cells = box.querySelectorAll('.ms-cell, .mcb-bar-row');
      const metas = box.querySelectorAll('.mcb-bmeta');
      let tot = 0;
      for (let i = 0; i < 6; i++) {
        const sv = sm.st[i];
        const evv = sm.ev[i] || 0;
        const bvv = sm.bs[i] || 0;
        tot += sv;
        if (vals[i]) {
          vals[i].textContent = String(sv);
        }
        const isP = i === sm.pi;
        const isM = i === sm.mi;
        if (lbls[i]) {
          lbls[i].textContent = _DIFF_ST_LBLS[i] + (isP ? '▲' : isM ? '▼' : '');
        }
        if (cells[i]) {
          cells[i].classList.toggle('ms-plus', isP);
          cells[i].classList.toggle('ms-minus', isM);
          cells[i].title = `${_DIFF_ST_LBLS[i]}: ${sv} (Base ${bvv}, IV ${sm.iv[i]}, EV ${evv})`;
          const subEl = cells[i].querySelector('.ms-ev, .ms-bs');
          if (subEl) {
            subEl.className = evv > 0 ? 'ms-ev' : 'ms-bs';
            subEl.textContent = evv > 0 ? String(evv) : `B${bvv}`;
          }
        }
        if (metas[i]) {
          metas[i].innerHTML = evv > 0 ? `B${bvv} <span class="mcb-ev">+${evv}</span>` : `B${bvv}`;
        }
      }
      const ivSet = new Set(sm.iv || []);
      const ivSum = ivSet.size === 1 ? `${sm.iv[0]} IV` : `IV ${(sm.iv || []).join('/')}`;
      const evTot = (sm.ev || []).reduce((a, b) => a + b, 0);
      const evSum = evTot > 0 ? `${evTot} EV` : '0 EV';
      const natShort = !sm.nat || sm.nat === 'Neutral / Rand' ? 'Neutral' : sm.nat;
      const natEff = sm.pi >= 0 && sm.mi >= 0 ? `+${_DIFF_ST_LBLS[sm.pi]} / −${_DIFF_ST_LBLS[sm.mi]}` : 'Neutral (±0%)';
      const meta = box.querySelector('.mcb-sf-meta');
      if (meta) {
        meta.dataset.natEff = natEff;
        meta.textContent = `${natEff} · ${tot}`;
      }
      const hdrWrap = box.querySelector('.ms-hdr, .mcb-sec-hdr');
      if (hdrWrap) {
        const bst = (sm.bs || []).reduce((a, b) => a + b, 0);
        hdrWrap.title = `${natShort} · ${ivSum} · ${evSum} · BST ${bst}`;
      }
      const hdrL = box.querySelector('.ms-hdr-l, .mcb-sec-ttl');
      if (hdrL) {
        hdrL.innerHTML = `<b>${esc(natShort)}</b> · ${esc(ivSum)} · ${evSum}`;
      }
    });
  }

  function syncDiffBtns() {
    const raw = document.documentElement.dataset.diff;
    const d = raw === 'easy' || raw === 'challenge' ? raw : 'normal';
    document.documentElement.dataset.diff = d;
    const ico = document.querySelector('#tb-diff-ico');
    const lbl = document.querySelector('#tb-diff-lbl');
    if (ico) {
      const ic = d === 'challenge' ? 'flame' : d === 'easy' ? 'leaf' : 'swords';
      const tone = d === 'challenge' ? 'ui-ic-amber' : d === 'easy' ? 'ui-ic-emerald' : 'ui-ic-red';
      ico.innerHTML = _trkUiIc(ic, tone);
    }
    if (lbl) {
      lbl.textContent = d === 'challenge' ? 'Challenge' : d === 'easy' ? 'Easy' : 'Normal';
    }
    document.querySelectorAll('.tb-opt-diff[data-diff-opt]').forEach((btn) => {
      const on = btn.dataset.diffOpt === d;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-checked', on ? 'true' : 'false');
    });
    const diffCards = [...document.querySelectorAll('.diff-card[data-diff-card]')];
    const isMobDiff = window.matchMedia && window.matchMedia('(max-width: 720px)').matches;
    const ensureDcCta = (cta) => {
      if (!cta) {
        return null;
      }
      let lbl = cta.querySelector('.dc-cta-lbl');
      if (!lbl) {
        const idle = cta.dataset.ctaIdle || cta.textContent.trim() || 'Select';
        if (!cta.dataset.ctaIdle) {
          cta.dataset.ctaIdle = idle;
        }
        cta.innerHTML = `${_trkUiIc('check', 'dc-cta-check')} <span class="dc-cta-lbl"></span>`;
        lbl = cta.querySelector('.dc-cta-lbl');
      } else {
        const check = cta.querySelector('.dc-cta-check, .ui-ic');
        if (check) {
          check.classList.add('dc-cta-check');
          check.classList.remove('ui-ic-emerald', 'ui-ic-red', 'ui-ic-amber');
        }
      }
      return lbl;
    };
    diffCards.forEach((card) => {
      const on = card.dataset.diffCard === d;
      const wasOn = card.classList.contains('active');
      card.classList.toggle('active', on);
      card.setAttribute('aria-checked', on ? 'true' : 'false');
      const cta = card.querySelector('.dc-cta');
      const lbl = ensureDcCta(cta);
      if (lbl) {
        lbl.textContent = on
          ? isMobDiff
            ? 'Active'
            : 'Active Difficulty'
          : isMobDiff
            ? 'Select'
            : cta.dataset.ctaIdle || 'Select';
      }
      // Pop the newly selected card  -  don't replay on boot / no-op re-syncs.
      if (on && !wasOn) {
        card.classList.remove('is-confirming');
        // Force restart so rapid re-clicks still animate.
        void card.offsetWidth;
        card.classList.add('is-confirming');
        window.setTimeout(() => {
          card.classList.remove('is-confirming');
        }, 280);
      }
    });
    const mobDet = document.querySelector('#diff-mob-detail');
    if (mobDet && diffCards.length > 0) {
      mobDet.dataset.diffCard = d;
      const existingPanes = mobDet.querySelectorAll('.diff-mob-pane[data-diff-pane]');
      if (existingPanes.length === diffCards.length) {
        existingPanes.forEach((pane) => {
          const on = pane.dataset.diffPane === d;
          pane.classList.toggle('active', on);
          pane.setAttribute('aria-hidden', on ? 'false' : 'true');
        });
      } else {
        mobDet.innerHTML = diffCards
          .map((card) => {
            const mode = card.dataset.diffCard || 'normal';
            const on = mode === d;
            const parts = ['.dc-pitch', '.dc-specs', '.dc-who'].map((sel) => card.querySelector(sel)?.outerHTML || '');
            return `<div class="diff-mob-pane${on ? ' active' : ''}" data-diff-pane="${mode}" aria-hidden="${on ? 'false' : 'true'}">${parts.join('')}</div>`;
          })
          .join('');
      }
    }
  }
  function setDifficulty(mode) {
    const d = mode === 'easy' || mode === 'challenge' ? mode : 'normal';
    if (document.documentElement.dataset.diff === d) {
      return;
    }
    const anchor = _findViewportAnchor('.diff-sec, .milestone-page, .boss-spread, .sd-card, .chapter');
    _withZeroScrollShift(anchor, () => {
      document.documentElement.dataset.diff = d;
      appState.diff = d;
      _savePref('bb2_guide_diff', d);
      // Paint card active/CTA transitions first  -  defer the page-wide level rewrite
      // so switching modes doesn't flash the whole guide behind the picker.
      syncDiffBtns();
      if (window._refreshJourneyBar) {
        window._refreshJourneyBar();
      }
    });
    requestAnimationFrame(() => {
      applyDiffScaling(document);
    });
  }
  syncDiffBtns();
  applyDiffScaling(document);
  if (window.matchMedia) {
    const _mqDiff = window.matchMedia('(max-width: 720px)');
    if (_mqDiff.addEventListener) {
      _mqDiff.addEventListener('change', () => {
        syncDiffBtns();
        applyDiffScaling(document);
      });
    }
  }

  function syncStarterBtns() {
    const raw = document.documentElement.dataset.starter;
    const s = ['snivy', 'tepig', 'oshawott'].includes(raw) ? raw : 'none';
    document.documentElement.dataset.starter = s;
    appState.starter = s;
    const ico = document.querySelector('#tb-st-ico');
    const spr = document.querySelector('#tb-st-btn-spr');
    const lbl = document.querySelector('#tb-st-lbl');
    const rst = document.querySelector('#tb-st-reset');
    const meta = _STARTER_META[s];
    if (meta && spr && ico && lbl) {
      const u = MON_IMG[meta.spr];
      if (u) {
        spr.src = u;
        spr.alt = meta.label;
        spr.style.display = 'inline-block';
        ico.style.display = 'none';
      } else {
        spr.style.display = 'none';
        ico.style.display = 'inline-flex';
      }
      lbl.textContent = meta.label;
    } else if (spr && ico && lbl) {
      spr.style.display = 'none';
      ico.style.display = 'inline-flex';
      if (!ico.querySelector('svg')) {
        ico.innerHTML =
          '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 14V7"/><path d="M8 7C8 4 5.5 2.5 2.5 3c0 3 2 4.5 5.5 4Z"/><path d="M8 9c0-3 2.5-4.5 5.5-4 0 3-2 4.5-5.5 4Z"/></svg>';
      }
      lbl.textContent = 'Starter';
    }
    if (rst) {
      rst.style.display = meta ? 'block' : 'none';
    }
    document.querySelectorAll('.tb-opt-st[data-st-opt]').forEach((btn) => {
      const on = btn.dataset.stOpt === s;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-checked', on ? 'true' : 'false');
    });
    document.querySelectorAll('.stvar-wrap').forEach((wrap) => {
      const emp = wrap.querySelector('.stvar-empty');
      if (emp) {
        const hideEmp = s !== 'none';
        emp.setAttribute('aria-hidden', hideEmp ? 'true' : 'false');
        if ('inert' in emp) {
          emp.inert = hideEmp;
        }
      }
      wrap.querySelectorAll('.stvar-pane').forEach((p) => {
        const active = s !== 'none' && p.classList.contains(`stvar-${s}`);
        p.setAttribute('aria-hidden', active ? 'false' : 'true');
        if ('inert' in p) {
          p.inert = !active;
        }
      });
    });
  }
  function setStarter(st, anchorEl, _fromGiftChoice) {
    const s = ['snivy', 'tepig', 'oshawott'].includes(st) ? st : 'none';
    const anchor = anchorEl || _findViewportAnchor('.gift-choice-card, .stvar-wrap, .sd-card, .mb-card, .chapter');
    _withZeroScrollShift(anchor, () => {
      document.documentElement.dataset.starter = s;
      _savePref('bb2_guide_starter', s === 'none' ? '' : s);
      syncStarterBtns();
      if (!_fromGiftChoice) {
        document.querySelectorAll('.gift-choice-card[data-starter-sync="1"]').forEach((card) => {
          applyGiftChoice(card, s === 'none' ? '' : s, true);
        });
      }
      if (window._refreshJourneyBar) {
        window._refreshJourneyBar();
      }
    });
  }
  const GIFT_CHOICE_KEY = 'bb2_guide_gift_choices_v1';
  let GIFT_CHOICES = {};
  try {
    GIFT_CHOICES = JSON.parse(localStorage.getItem(GIFT_CHOICE_KEY) || '{}') || {};
  } catch {
    GIFT_CHOICES = {};
  }
  function saveGiftChoices() {
    try {
      localStorage.setItem(GIFT_CHOICE_KEY, JSON.stringify(GIFT_CHOICES));
    } catch {}
  }
  function previewGiftChoice(optEl, idx) {
    const card = optEl ? optEl.closest('.gift-choice-card') : null;
    if (!card) {
      return;
    }
    card
      .querySelectorAll('.gp-choice-opt')
      .forEach((o) => o.classList.toggle('previewing', Number(o.dataset.choiceIdx) === idx));
    card.querySelectorAll('.gp-choice-pane').forEach((p) => {
      const on = Number(p.dataset.choicePane) === idx;
      p.classList.toggle('active', on);
      p.inert = !on;
      p.setAttribute('aria-hidden', on ? 'false' : 'true');
    });
  }
  function renderGiftChoiceState(card, chosenVal) {
    const opts = [...card.querySelectorAll('.gp-choice-opt')];
    const statusEl = card.querySelector('[data-choice-status]');
    let chosenOpt = null;
    opts.forEach((o) => {
      const val = o.dataset.choiceVal;
      const nm = o.dataset.choiceNm || val;
      const isClaimed = Boolean(chosenVal) && val === chosenVal;
      const isSkipped = Boolean(chosenVal) && val !== chosenVal;
      o.classList.toggle('claimed', isClaimed);
      o.classList.toggle('skipped', isSkipped);
      const ico = o.querySelector('.gp-claim-ico');
      const txt = o.querySelector('.gp-claim-txt');
      const btn = o.querySelector('.gp-claim-btn');
      if (isClaimed) {
        chosenOpt = o;
        // Inherit button text colour (white/dark)  -  never force emerald on the green fill
        if (ico) {
          ico.innerHTML = _trkUiIc('check');
        }
        if (txt) {
          txt.innerHTML = 'Claimed<span class="gp-claim-long"> · In Pokédex</span>';
        }
        if (btn) {
          btn.title = `Click to unclaim ${nm}`;
        }
      } else if (isSkipped) {
        if (ico) {
          ico.textContent = ' - ';
        }
        if (txt) {
          txt.innerHTML = 'Switch<span class="gp-claim-long"> Pick</span>';
        }
        if (btn) {
          btn.title = `Switch your choice to ${nm} (unchecks previous pick)`;
        }
      } else {
        if (ico) {
          ico.innerHTML = _trkUiIc('dot');
        }
        if (txt) {
          txt.innerHTML = `Claim<span class="gp-claim-long"> ${esc(nm)}</span>`;
        }
        if (btn) {
          btn.title = `Claim ${nm} (marks others skipped & adds to Pokédex)`;
        }
      }
    });
    if (statusEl) {
      if (chosenOpt) {
        statusEl.innerHTML = `${_trkUiIc('check')} ${esc(chosenOpt.dataset.choiceNm)}<span class="k-extra"> · In Pokédex</span>`;
        statusEl.title = `Claimed: ${chosenOpt.dataset.choiceNm} · In Pokédex`;
        statusEl.classList.add('claimed');
      } else {
        statusEl.innerHTML = `${_trkUiIc('dot')} Choose 1<span class="k-extra"> of ${opts.length}</span>`;
        statusEl.title = `Choose 1 of ${opts.length}`;
        statusEl.classList.remove('claimed');
      }
    }
    if (chosenOpt) {
      previewGiftChoice(chosenOpt, Number(chosenOpt.dataset.choiceIdx));
    } else {
      card.querySelectorAll('.gp-choice-pane').forEach((p) => {
        const on = p.classList.contains('active');
        p.inert = !on;
        p.setAttribute('aria-hidden', on ? 'false' : 'true');
      });
    }
  }
  function applyGiftChoice(card, nextVal, fromStarterSync) {
    if (!card) {
      return;
    }
    const grp = card.dataset.choiceGroup || '';
    if (!grp) {
      return;
    }
    const prevVal = GIFT_CHOICES[grp] || '';
    const opts = [...card.querySelectorAll('.gp-choice-opt')];
    const prevOpt = opts.find((o) => o.dataset.choiceVal === prevVal);
    const nextOpt = opts.find((o) => o.dataset.choiceVal === nextVal);
    const trkKey = `gift:choice:${grp}`;

    if (prevOpt && prevOpt !== nextOpt) {
      const prevPidx = prevOpt.dataset.choicePidx;
      if (prevPidx && TRK[`mon:${prevPidx}`]) {
        delete TRK[`mon:${prevPidx}`];
        syncTrkKey(`mon:${prevPidx}`);
      }
    }
    if (nextOpt) {
      GIFT_CHOICES[grp] = nextVal;
      TRK[trkKey] = 1;
      const nextPidx = nextOpt.dataset.choicePidx;
      if (nextPidx) {
        TRK[`mon:${nextPidx}`] = 1;
        syncTrkKey(`mon:${nextPidx}`);
      }
    } else {
      delete GIFT_CHOICES[grp];
      delete TRK[trkKey];
    }
    saveGiftChoices();
    saveTrk();
    syncTrkKey(trkKey);
    renderGiftChoiceState(card, nextOpt ? nextVal : '');
    updateTrackerBtn();
    appState.trkVersion++;
    if (!fromStarterSync && card.dataset.starterSync === '1') {
      setStarter(nextOpt ? nextVal : 'none', card, true);
    }
  }
  function claimGiftChoice(card, val) {
    if (!card) {
      return;
    }
    const grp = card.dataset.choiceGroup || '';
    const cur = GIFT_CHOICES[grp] || '';
    applyGiftChoice(card, cur === val ? '' : val, false);
  }
  function hydrateGiftChoices() {
    const curStarter = ['snivy', 'tepig', 'oshawott'].includes(document.documentElement.dataset.starter)
      ? document.documentElement.dataset.starter
      : '';
    document.querySelectorAll('.gift-choice-card').forEach((card) => {
      const grp = card.dataset.choiceGroup || '';
      let val = GIFT_CHOICES[grp] || '';
      if (card.dataset.starterSync === '1') {
        if (curStarter && curStarter !== val) {
          val = curStarter;
          GIFT_CHOICES[grp] = val;
          saveGiftChoices();
        } else if (!curStarter && val) {
          document.documentElement.dataset.starter = val;
          _savePref('bb2_guide_starter', val);
          syncStarterBtns();
        }
      }
      if (val) {
        const opt = card.querySelector(`.gp-choice-opt[data-choice-val="${CSS.escape(val)}"]`);
        const trkKey = `gift:choice:${grp}`;
        let dirty = false;
        if (!TRK[trkKey]) {
          TRK[trkKey] = 1;
          dirty = true;
        }
        if (opt?.dataset?.choicePidx && !TRK[`mon:${opt.dataset.choicePidx}`]) {
          TRK[`mon:${opt.dataset.choicePidx}`] = 1;
          syncTrkKey(`mon:${opt.dataset.choicePidx}`);
          dirty = true;
        }
        if (dirty) {
          saveTrk();
          syncTrkKey(trkKey);
          updateTrackerBtn();
        }
      }
      renderGiftChoiceState(card, val);
    });
  }
  function switchLocalVar(btn, paneId) {
    const box = btn.closest('.var-switcher');
    if (!box) {
      return;
    }
    box.querySelectorAll('.lvar-btn').forEach((b) => b.classList.remove('active'));
    box.querySelectorAll('.lvar-pane').forEach((p) => p.classList.remove('active'));
    btn.classList.add('active');
    const target = document.querySelector(`#${paneId}`);
    if (target) {
      target.classList.add('active');
    }
  }
  function switchGiftEvo(btn, idx) {
    const box = btn.closest('.gp-evo-box');
    if (!box) {
      return;
    }
    box.querySelectorAll('.gp-evo-tab').forEach((b, i) => b.classList.toggle('active', i === idx));
    box.querySelectorAll('.gp-evo-pane').forEach((p) => p.classList.toggle('active', Number(p.dataset.ep) === idx));
  }
  syncStarterBtns();
  hydrateGiftChoices();

  // Unified Header Dropdown Popovers (Reference, Starter, Difficulty) + Live Journey Path Scroll-Spy
  function positionTopMenu(w) {
    if (!w?.classList.contains('open')) {
      return;
    }
    const pop = w.querySelector('.tb-pop');
    const btn = w.querySelector('button[aria-expanded]');
    if (!pop || !btn) {
      return;
    }
    if (window.innerWidth <= 720) {
      const tr = btn.getBoundingClientRect();
      const popW = pop.offsetWidth || pop.getBoundingClientRect().width || 278;
      const { top, left } = computeTopMenuPosition(tr, popW, window.innerWidth, 8, 12);
      pop.style.top = `${top}px`;
      pop.style.left = `${left}px`;
      pop.style.right = 'auto';
    } else {
      pop.style.top = '';
      pop.style.left = '';
      pop.style.right = '';
      const pr = pop.getBoundingClientRect();
      if (pr.left < 8) {
        pop.style.right = `${Math.round(pr.left - 8)}px`;
      }
    }
  }
  function closeAllTopMenus(exceptId) {
    appState.refOpen = false;
    appState.toolsOpen = false;
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    document.querySelectorAll('#site-header .tb-dd.open').forEach((w) => {
      if (exceptId && w.id === exceptId) {
        return;
      }
      w.classList.remove('open');
      const b = w.querySelector('button[aria-expanded]');
      if (b) {
        b.setAttribute('aria-expanded', 'false');
      }
      const pop = w.querySelector('.tb-pop');
      if (pop) {
        pop.style.top = '';
        pop.style.left = '';
        pop.style.right = '';
      }
    });
  }
  function toggleTopMenu(wrapId, ev) {
    if (ev) {
      ev.stopPropagation();
    }
    const w = document.querySelector(`#${wrapId}`);
    if (!w) {
      return;
    }
    const wasOpen = w.classList.contains('open');
    closeAllTopMenus(wrapId);
    const open = !wasOpen;
    w.classList.toggle('open', open);
    const b = w.querySelector('button[aria-expanded]');
    if (b) {
      b.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    if (open) {
      positionTopMenu(w);
    } else {
      const pop = w.querySelector('.tb-pop');
      if (pop) {
        pop.style.top = '';
        pop.style.left = '';
        pop.style.right = '';
      }
    }
  }
  window.addEventListener(
    'resize',
    () => {
      document.querySelectorAll('#site-header .tb-dd.open').forEach(positionTopMenu);
    },
    { passive: true },
  );
  function toggleRefMenu(ev) {
    ev?.stopPropagation();
    appState.refOpen = !appState.refOpen;
  }
  function closeRefMenu() {
    closeAllTopMenus();
  }
  document.addEventListener('click', (e) => {
    // Clicks inside the settings menu / team popover (or their toggles) keep them open
    if (!e.target.closest?.('.tb-dd, .qx-mob-pop, .qx-team-pop, #tb-menu-btn, #tb-team-btn')) {
      closeAllTopMenus();
    }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      closeAllTopMenus();
    }
  });

  // Svelte may replace the header without remounting the guide engine.
  let journeyBindings = new AbortController();
  function initJourneyScrollSpy() {
    journeyBindings.abort();
    journeyBindings = new AbortController();
    const { signal } = journeyBindings;
    syncHeaderOffsetVar();
    const fill = document.querySelector('#journey-fill');
    const nowTxt = document.querySelector('#hdr-now-txt');
    const nowDot = document.querySelector('#hdr-now-dot');
    const dexLink = document.querySelector('#tb-dex-link');
    const typesLink = document.querySelector('#tb-types-link');
    const refBtn = document.querySelector('#tb-ref-btn');
    // Scope the live collection to the track so scrolling never rescans mounted chapters.
    const jBar = document.getElementById('journey-bar');
    const stepNodes = jBar?.getElementsByClassName('j-step');
    const liveSteps = () => Array.from(stepNodes ?? []);
    let steps = liveSteps();
    if (steps.length === 0 || !fill) {
      return;
    }

    const guide = document.getElementById('view-guide');
    if (document.documentElement.dataset.safari === '1' && guide) guidePages = createGuidePages(guide, steps);

    const extraAnchors = [{ id: 'toc', title: 'Map & Table of Contents', color: '#fbbf24', area: 'intro' }];
    /** @type {{ el: HTMLElement, secEl: Element | null, bossEl: Element | null, title: string, color: string }[]} */
    let stepTargets = [];
    /** @type {{ el: Element | null, title: string, color: string, area: string, idx: number }[]} */
    let allLocs = [];

    const rebuildStepTargets = () => {
      steps = liveSteps();
      stepTargets = steps.map((el) => ({
        el,
        secEl: document.getElementById(el.dataset.sec),
        bossEl: el.dataset.boss ? document.getElementById(`boss-${el.dataset.boss}`) : null,
        title: el.dataset.title || '',
        color: el.dataset.color || '#fbbf24',
      }));
      allLocs = [
        ...stepTargets.map((s, idx) => ({ el: s.secEl, title: s.title, color: s.color, area: 'step', idx })),
        ...extraAnchors.map((a) => ({
          el: document.getElementById(a.id),
          title: a.title,
          color: a.color,
          area: a.area,
          idx: -1,
        })),
      ].filter((x) => x.el);
    };
    rebuildStepTargets();

    let raf = 0;
    let lastStep = -1;
    let cachedDocH = -1;
    let cachedWinW = -1;
    let cachedYs = [];
    let cachedLocTops = [];

    let cachedTrackLeft = 16;
    let cachedTrackW = 1;
    let cachedCenters = [];

    function getScrollY() {
      return window.scrollY || window.pageYOffset || document.documentElement.scrollTop || document.body.scrollTop || 0;
    }

    function measure(force) {
      const docH = document.documentElement.scrollHeight || document.body.scrollHeight || 0;
      const winW = window.innerWidth || 0;
      if (stepNodes?.length !== steps.length || steps.some((el, i) => el !== stepNodes[i])) {
        rebuildStepTargets();
        lastStep = -1;
        force = true;
      }
      if (!force && docH === cachedDocH && winW === cachedWinW && cachedYs.length === stepTargets.length) {
        return;
      }
      cachedDocH = docH;
      cachedWinW = winW;
      const sy = getScrollY();
      cachedYs = stepTargets.map((s, idx) => {
        if (idx === 0) {
          return 0;
        }
        // RED (and any future battle-only stop) uses data-sec="boss-…"  -  prefer that block over the chapter shell
        if (s.el.dataset.sec && String(s.el.dataset.sec).startsWith('boss-')) {
          if (!s.bossEl || !s.bossEl.isConnected) {
            s.bossEl =
              document.getElementById(s.el.dataset.sec) ||
              (s.el.dataset.boss ? document.getElementById(`boss-${s.el.dataset.boss}`) : null);
          }
          if (s.bossEl && s.bossEl.isConnected) {
            return Math.max(0, s.bossEl.getBoundingClientRect().top + sy);
          }
        }
        if ((!s.secEl || !s.secEl.isConnected) && s.el.dataset.sec) {
          s.secEl = document.getElementById(s.el.dataset.sec);
        }
        if (s.secEl && s.secEl.isConnected) {
          return Math.max(0, s.secEl.getBoundingClientRect().top + sy);
        }
        const fbId = s.el.dataset.fallbackSec;
        const fbEl = fbId ? document.querySelector(`#${fbId}`) : null;
        if (fbEl && fbEl.isConnected) {
          const r = fbEl.getBoundingClientRect();
          return Math.max(0, r.top + sy + r.height * 0.65);
        }
        return Infinity;
      });
      cachedLocTops = allLocs.map((loc) =>
        loc.el && loc.el.isConnected ? loc.el.getBoundingClientRect().top + sy : Infinity,
      );

      const track = fill.parentElement;
      if (track && steps.length > 1) {
        cachedCenters = steps.map((st) => st.offsetLeft + st.offsetWidth / 2);
        const firstC = cachedCenters[0];
        const lastC = cachedCenters.at(-1);
        if (lastC > firstC) {
          track.style.left = `${firstC.toFixed(1)}px`;
          track.style.right = 'auto';
          track.style.width = `${(lastC - firstC).toFixed(1)}px`;
          cachedTrackLeft = firstC;
          cachedTrackW = lastC - firstC;
        } else {
          cachedTrackLeft = track.offsetLeft;
          cachedTrackW = Math.max(1, track.offsetWidth);
        }
        // Reveal only after left/width are set so the CSS fallback does not flash a shorter track.
        track.classList.add('is-ready');
      }
    }

    // ── Click or tap the guide track ────────────────────────────────────────
    // Inverse of update()'s fill mapping: an x position on the track (journey-inner coords)
    // Becomes the exact scrollY whose progress fill would end at that x.
    function trackXToScrollY(x) {
      measure(false);
      const n = cachedYs.length;
      if (n < 2 || cachedCenters.length !== n) {
        return null;
      }
      const ys = cachedYs;
      const hdrOff = getStickyHeaderOffset();
      const maxScrollY = Math.max(0, (document.documentElement.scrollHeight || 0) - (window.innerHeight || 900));
      const c = cachedCenters;
      if (x <= c[0]) {
        return 0;
      }
      // Last milestone is Trainer Red  -  selecting it lands on the battle, not the page footer
      if (x >= c[n - 1]) {
        if (!isFinite(ys[n - 1])) {
          return maxScrollY;
        }
        return Math.max(0, Math.min(maxScrollY, Math.round(ys[n - 1] - hdrOff)));
      }
      let i = 0;
      while (i < n - 2 && x > c[i + 1]) {
        i++;
      }
      const f = Math.max(0, Math.min(1, (x - c[i]) / Math.max(1, c[i + 1] - c[i])));
      let sy;
      if (i === 0) {
        sy = f * Math.max(1, ys[1] - hdrOff);
      } else {
        if (!isFinite(ys[i]) || !isFinite(ys[i + 1])) {
          return null;
        }
        sy = ys[i] + f * (ys[i + 1] - ys[i]) - hdrOff;
      }
      return Math.max(0, Math.min(maxScrollY, Math.round(sy)));
    }

    let pendingSeek = 0;
    let seekX = 0;
    (function bindTrackClicks() {
      const bar = document.querySelector('#journey-bar');
      const inner = document.querySelector('#journey-inner') || bar;
      if (!bar || !inner) {
        return;
      }

      // Viewport→content: getBoundingClientRect already reflects bar.scrollLeft.
      const contentX = (clientX) => clientX - inner.getBoundingClientRect().left;
      /** Paint fill + current step from track X while the destination loads. */
      const paintSeek = (x) => {
        if (!fill || cachedCenters.length < 2 || cachedTrackW <= 1) {
          return;
        }
        const px = Math.max(0, Math.min(cachedTrackW, x - cachedTrackLeft));
        fill.style.transform = `scaleX(${(px / cachedTrackW).toFixed(4)})`;
        let best = 0;
        for (let i = 0; i < cachedCenters.length; i++) {
          if (cachedCenters[i] <= x + 0.5) {
            best = i;
          }
        }
        if (lastStep !== best) {
          lastStep = best;
          steps.forEach((step, index) => {
            if (index === best) {
              step.setAttribute('aria-current', 'step');
            } else {
              step.removeAttribute('aria-current');
            }
            step.classList.toggle('current', index === best);
            step.classList.toggle('passed', index < best);
          });
        }
      };
      const seek = async (x) => {
        seekX = x;
        measure(false);
        if (guidePages) {
          const closest = cachedCenters.reduce(
            (best, center, i) => (Math.abs(center - x) < Math.abs(cachedCenters[best] - x) ? i : best),
            0,
          );
          scrollToAnchor(steps[closest].dataset.sec, { milestone: true, behavior: 'instant', updateHash: true });
          return;
        }
        const next = cachedCenters.findIndex((center) => center > x);
        const section = stepTargets[next < 0 ? stepTargets.length - 1 : Math.max(0, next - 1)]?.secEl;
        if (section?.dataset.chunk) prefetchSectionChunk(section.dataset.chunk);
        paintSeek(x);
        const token = ++_anchorJumpToken;
        pendingSeek = token;
        const current = () => !signal.aborted && token === _anchorJumpToken && appState.view === 'guide';
        // A seek prepares content far outside the current viewport. Protect it
        // from the same eviction pass that chapter links already defer.
        pendingLandingToken = token;
        let y;
        try {
          y = await Effect.runPromise(prepareGuideLanding(() => trackXToScrollY(x), current));
        } finally {
          if (pendingLandingToken === token) pendingLandingToken = null;
          if (pendingSeek === token) pendingSeek = 0;
        }
        if (!current() || y == null) return;
        _scrollDir = 0;
        _scrollVelocity = 0;
        _setFastScrolling(false);
        window.scrollTo({ top: y, behavior: 'instant' });
        _lastScrollY = getScrollY();
        _lastScrollTs = performance.now();
        syncStickyCardTitles();
        _scheduleFlushVisibleLazy();
        _scheduleMountDrain();
        update(true, true);
      };
      // Keep an earlier chapter at its original height until the click. If
      // the pointer leaves, restore normal flow and preserve the reader's spot.
      let intentTimer;
      let intentId = 0;
      const staged = new Map();
      const cancelIntent = () => {
        clearTimeout(intentTimer);
        intentId++;
        for (const [chapter, style] of staged) {
          const before = chapter.getBoundingClientRect();
          Object.assign(chapter.style, style);
          if (before.height && before.bottom <= 0) {
            // The browser may already have anchored the viewport. Correct
            // only the remaining displacement, not the full height change.
            const delta = chapter.getBoundingClientRect().bottom - before.bottom;
            if (Math.abs(delta) > 1) {
              window.scrollBy({ top: delta, behavior: 'instant' });
              _lastScrollY = window.scrollY;
              _lastScrollTs = performance.now();
            }
          }
        }
        staged.clear();
      };
      const warmMilestone = (event) => {
        const step = event.target.closest('.j-step');
        if (!step || step.contains(event.relatedTarget) || event.pointerType === 'touch' || appState.view !== 'guide')
          return;
        const chapter = document.getElementById(step.dataset.sec);
        if (guidePages) {
          if (chapter?.dataset.chunk && !navigator.connection?.saveData) prefetchSectionChunk(chapter.dataset.chunk);
          return;
        }
        if (!chapter?.matches('section.chapter') || navigator.connection?.saveData) return;
        if (staged.has(chapter)) return;
        cancelIntent();
        const intent = intentId;
        const current = () => {
          if (intent !== intentId || appState.view !== 'guide' || !chapter.isConnected || _isFastScrolling)
            return false;
          const rect = chapter.getBoundingClientRect();
          return rect.top >= innerHeight || rect.bottom <= 0;
        };
        const prepare = async () => {
          if (!current()) return;
          const url = chapter.dataset.chunk;
          if (url) {
            // A speculative failure must never show the route's retry UI.
            await fetchSectionChunk(url);
            if (!current() || chapter.dataset.chunk !== url) return;
            reserveChapter(chapter, staged);
            await hydrateSection(chapter, { intent: true });
          }
          if (!current()) return;
          // Tall windows can include the first route map. Prepare that one
          // block only when it will be visible under the sticky header.
          const first = chapter.querySelector('.vblock');
          const top = _computeAnchorY(chapter, {}) - window.scrollY;
          if (first && !first.dataset.vbMounted && first.getBoundingClientRect().top < top + innerHeight) {
            reserveChapter(chapter, staged);
            await _mountVBlock(first, { intent: true, skipAnchor: staged.has(chapter) });
          }
          if (!current()) return;
          const bottom = _computeAnchorY(chapter, {}) - window.scrollY + innerHeight;
          const images = [...chapter.querySelectorAll('img')].filter((img) => {
            const box = img.getBoundingClientRect();
            return box.height && box.top < bottom;
          });
          for (const img of images) {
            if (img.matches('[data-map],[data-mon],[data-trspr],[data-item]')) _hydrateImgEl(img);
            if (img.getAttribute('src') && !img.complete) {
              img.loading = 'eager';
              img.decode().catch(() => {});
            }
          }
        };
        const warm = () => void prepare().catch(() => {});
        if (event.type === 'pointerdown') {
          if (event.button === 0 && event.isPrimary) warm();
        } else {
          intentTimer = setTimeout(warm, 65);
        }
      };
      bar.addEventListener('pointerover', warmMilestone, { signal });
      bar.addEventListener('focusin', warmMilestone, { signal });
      bar.addEventListener('pointerdown', warmMilestone, { signal });
      bar.addEventListener(
        'pointerout',
        (event) => {
          if (!event.target.closest('.j-step')?.contains(event.relatedTarget)) cancelIntent();
        },
        { signal },
      );
      window.addEventListener('wheel', cancelIntent, { passive: true, signal });
      window.addEventListener('resize', cancelIntent, { signal });
      window.addEventListener(
        'keydown',
        (event) => {
          if (event.key !== 'Enter') cancelIntent();
        },
        { signal },
      );
      window.addEventListener('touchstart', cancelIntent, { passive: true, signal });
      bar.addEventListener('focusout', cancelIntent, { signal });
      signal.addEventListener('abort', cancelIntent, { once: true });
      // A native touch pan cancels the pointer. A mouse drag can still produce
      // a click on the common ancestor of its endpoints. Ignore that click.
      let press;
      bar.addEventListener(
        'pointerdown',
        (event) => {
          if (event.isPrimary) press = { x: event.clientX, y: event.clientY };
        },
        { passive: true, signal },
      );
      bar.addEventListener(
        'pointercancel',
        () => {
          press = null;
          cancelIntent();
        },
        { passive: true, signal },
      );
      // Milestone chips: native hash scroll ignores sticky offset / lazy settle and leaves the
      // fill parked on the previous step ("just before 3"). Route through scrollToAnchor instead.
      bar.addEventListener(
        'click',
        (e) => {
          if (appState.view !== 'guide') {
            return;
          }
          const start = press;
          press = null;
          if (e.detail && (!start || Math.hypot(e.clientX - start.x, e.clientY - start.y) > 8)) {
            e.preventDefault();
            e.stopPropagation();
            return;
          }
          const step = e.target?.closest?.('.j-step');
          if (!step) {
            if (e.detail) seek(contentX(e.clientX));
            return;
          }
          const raw = step.getAttribute('href') || '';
          const id = (step.dataset.sec || raw.replace(/^#/, '') || '').trim();
          if (!id) {
            return;
          }
          e.preventDefault();
          e.stopPropagation();
          const chapter = document.getElementById(id);
          if (staged.has(chapter)) {
            Object.assign(chapter.style, staged.get(chapter));
            staged.delete(chapter);
          }
          cancelIntent();
          if (typeof scrollToAnchor === 'function') {
            scrollToAnchor(id, {
              milestone: true,
              behavior: scrollBehavior(),
              centerIfSmall: false,
              updateHash: true,
            });
          }
        },
        { signal },
      );
      const cancelSeek = () => {
        pendingSeek = 0;
      };
      globalThis.addEventListener('wheel', cancelSeek, { passive: true, signal });
      globalThis.addEventListener('keydown', cancelSeek, { signal });
      signal.addEventListener('abort', cancelSeek, { once: true });
      globalThis.addEventListener('pointerdown', cancelSeek, { passive: true, signal });
    })();

    function update(forceMeasure, instantScroll) {
      raf = 0;
      if (_isBootHydrating || signal.aborted) {
        return;
      }
      const sy = getScrollY();
      const btt = document.getElementById('btt-btn');
      if (btt) {
        btt.classList.toggle('show', sy > 560);
      }
      const curView = document.documentElement.dataset.view || 'guide';
      if (curView === 'dex' || curView === 'profile' || curView === 'patcher' || curView === 'map') {
        return;
      }
      if (curView === 'ref') {
        const activePageDef = appState.activeRefPage ? REF_PAGE_BY_ID[appState.activeRefPage] : null;
        if (dexLink) {
          dexLink.classList.remove('active');
        }
        if (typesLink) {
          typesLink.classList.remove('active');
        }
        if (refBtn) {
          refBtn.classList.add('active');
        }
        if (nowTxt && nowDot) {
          const title = activePageDef ? activePageDef.shortTitle : 'Reference & Appendices';
          if (nowTxt.textContent !== title) nowTxt.textContent = title;
          nowDot.style.background = '#a855f7';
          nowDot.style.boxShadow = '0 0 8px #a855f7';
        }
        return;
      }
      measure(!!forceMeasure);
      const headerHeight = _lastTopbarH > 0 ? _lastTopbarH : getTopbarHeight();
      const hdrOff = computeStickyHeaderOffset(headerHeight);
      // Chapters dock via scroll-margin ≈ topbar−14; spy used topbar+12 and needed a wide slop.
      // Match the chapter land offset so a chip jump isn't stuck on the previous step.
      const spySlop = Math.max(24, Math.round(hdrOff - headerHeight + 18));
      const y = sy <= 2 ? 0 : sy + hdrOff;
      const ys = cachedYs;
      const n = ys.length;

      // Continuous smooth yellow progress fill from pixel 0 (Intro) through every milestone dot to End
      const maxScrollY = Math.max(
        1,
        (document.documentElement.scrollHeight || document.body.scrollHeight || 0) - (window.innerHeight || 900),
      );
      const atBottom = sy >= maxScrollY - 6;
      let prog = 0;
      let curIdx = 0;
      if (guidePages && curView === 'guide') {
        curIdx = guidePages.index;
      } else if (atBottom) {
        curIdx = n - 1;
      } else {
        for (let i = 0; i < n; i++) {
          if (y + spySlop >= ys[i]) {
            curIdx = i;
          }
        }
      }
      if (guidePages && curView === 'guide') {
        prog = curIdx + (curIdx < n - 1 ? Math.min(1, Math.max(0, sy / Math.max(1, maxScrollY))) : 0);
      } else if (curIdx >= n - 1) {
        prog = n - 1;
      } else if (curIdx === 0) {
        const seg = Math.max(1, ys[1] - hdrOff);
        const frac = Math.max(0, Math.min(1, sy / seg));
        prog = frac;
      } else {
        const seg = Math.max(1, ys[curIdx + 1] - ys[curIdx]);
        const frac = Math.max(0, Math.min(1, (y - ys[curIdx]) / seg));
        prog = curIdx + frac;
      }

      let fillRatio = 0;
      if (cachedCenters.length === n && cachedTrackW > 1 && n > 1) {
        const i0 = Math.max(0, Math.min(n - 1, Math.floor(prog)));
        const i1 = Math.min(n - 1, i0 + 1);
        const f = prog - i0;
        const c0 = cachedCenters[i0];
        const c1 = cachedCenters[i1];
        const px = Math.max(0, Math.min(cachedTrackW, c0 + (c1 - c0) * f - cachedTrackLeft));
        fillRatio = px / cachedTrackW;
      } else {
        fillRatio = n > 1 ? Math.max(0, Math.min(1, prog / (n - 1))) : 0;
      }
      // Keep the clicked position visible until its destination is ready.
      if (pendingSeek !== _anchorJumpToken) pendingSeek = 0;
      if (pendingSeek !== 0) {
        const px = Math.max(0, Math.min(cachedTrackW, seekX - cachedTrackLeft));
        fill.style.transform = `scaleX(${(cachedTrackW > 1 ? px / cachedTrackW : fillRatio).toFixed(4)})`;
      } else if (guidePages) {
        // The dock is hidden in other views. Use the painted width on Safari
        // so returning to Intro cannot reuse a previously scaled fill layer.
        fill.style.transform = 'none';
        fill.style.width = (fillRatio * 100).toFixed(2) + '%';
      } else {
        fill.style.transform = `scaleX(${fillRatio.toFixed(4)})`;
      }

      // Highlight current location across chapters + appendices + Pokédex
      let best = null;
      let bestTop = -Infinity;
      for (let i = 0; i < allLocs.length; i++) {
        const top = cachedLocTops[i];
        if (top <= sy + hdrOff + 6 && top >= bestTop) {
          bestTop = top;
          best = allLocs[i];
        }
      }
      if (guidePages && curView === 'guide') best = stepTargets[curIdx];
      const curStepEl = steps[curIdx];
      const stepChanged = lastStep !== curIdx;
      if (!pendingSeek && stepChanged) {
        lastStep = curIdx;
        steps.forEach((step, index) => {
          if (index === curIdx) {
            step.setAttribute('aria-current', 'step');
          } else {
            step.removeAttribute('aria-current');
          }
          step.classList.toggle('current', index === curIdx);
          step.classList.toggle('passed', index < curIdx);
        });
      }
      // Preserve manual horizontal scrolling across hydration and layout refreshes.
      if (
        stepChanged &&
        !pendingSeek &&
        jBar &&
        curStepEl &&
        !jBar.querySelector('.j-step:focus-visible') &&
        jBar.scrollWidth > jBar.clientWidth + 4
      ) {
        const targetLeft = Math.min(
          jBar.scrollWidth - jBar.clientWidth,
          Math.max(0, curStepEl.offsetLeft - jBar.clientWidth / 2 + curStepEl.offsetWidth / 2),
        );
        if (Math.abs(jBar.scrollLeft - targetLeft) > 36) {
          if (instantScroll || _isFastScrolling) {
            jBar.scrollLeft = targetLeft;
          } else {
            jBar.scrollTo({ left: targetLeft, behavior: scrollBehavior() });
          }
          if (typeof _updateOneScrollEdge === 'function') {
            _updateOneScrollEdge(jBar);
          }
        }
      }
      if (dexLink) {
        dexLink.classList.toggle('active', document.documentElement.dataset.view === 'dex');
      }
      // One page = one highlighted nav item: scrolling the Walkthrough never lights Reference / Types
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (best && nowTxt && nowDot) {
        if (nowTxt.textContent !== best.title) nowTxt.textContent = best.title;
        nowDot.style.background = best.color;
        nowDot.style.boxShadow = `0 0 8px ${best.color}`;
      } else if (nowTxt && nowDot && sy < 400) {
        if (nowTxt.textContent !== 'Map & Contents') nowTxt.textContent = 'Map & Contents';
        nowDot.style.background = '#fbbf24';
        nowDot.style.boxShadow = '0 0 8px #fbbf24';
      }
    }
    function sched() {
      if (!raf) {
        raf = requestAnimationFrame(() => {
          update(false, false);
        });
      }
    }
    window._refreshJourneyBar = (instant, resetSelection = false) => {
      if (resetSelection) {
        pendingSeek = 0;
        lastStep = -1;
      }
      update(true, Boolean(instant));
    };
    window.addEventListener('scroll', sched, { passive: true, signal });
    window.addEventListener(
      'resize',
      () => {
        update(true, false);
      },
      { passive: true, signal },
    );
    window.addEventListener(
      'load',
      () => {
        if (!_isBootHydrating) {
          update(true, false);
        }
      },
      { passive: true, signal },
    );
    window.addEventListener(
      'hashchange',
      () =>
        setTimeout(() => {
          update(false, false);
        }, 60),
      { passive: true, signal },
    );
    if (!_isBootHydrating) {
      update(true, true);
    }
  }
  document.addEventListener('guide:header-mounted', initJourneyScrollSpy);
  initJourneyScrollSpy();

  // Four-Page View Switcher (Walkthrough <-> Reference Compendium <-> Volume 2 National Pokédex <-> Trainer Profile & LiveSync)
  let _savedGuideScrollY = 0;
  function viewForAnchor(id) {
    if (!id) {
      return 'guide';
    }
    if (id === 'vol2-dex' || id === 'view-dex') {
      return 'dex';
    }
    if (isToolAnchor(id)) {
      return 'profile';
    }
    if (id === 'vol-patcher' || id === 'view-patcher') {
      return 'patcher';
    }
    if (id === 'world-map' || id === 'view-map') {
      return 'map';
    }
    if (id === 'vol-methodology' || id === 'view-methodology' || id.startsWith('methodology-')) {
      return 'methodology';
    }
    if (id === 'vol-credits' || id === 'view-credits' || id.startsWith('credits-')) {
      return 'credits';
    }
    if (id === 'vol-features' || id === 'view-features' || id.startsWith('features-')) {
      return 'features';
    }
    if (
      id === 'vol-ref' ||
      id === 'view-ref' ||
      id === 'controls-options' ||
      id === 'type-chart-sec' ||
      id === 'trainers-school' ||
      id.startsWith('app-') ||
      isRefSubAnchor(id)
    ) {
      return 'ref';
    }
    const _imap = getIdMapSync();
    const _imapSec = _imap && _imap[id] ? String(_imap[id]).split(':')[0] : '';
    if (REF_SEC_SET.has(id) || (_imapSec && REF_SEC_SET.has(_imapSec))) {
      return 'ref';
    }
    const el = document.querySelector(`#${id}`);
    if (el && el.closest) {
      if (el.closest('#view-ref')) {
        return 'ref';
      }
      if (el.closest('#view-dex')) {
        return 'dex';
      }
      if (el.closest('#view-profile')) {
        return 'profile';
      }
      if (el.closest('#view-patcher')) {
        return 'patcher';
      }
      if (el.closest('#view-methodology')) {
        return 'methodology';
      }
      if (el.closest('#view-credits')) {
        return 'credits';
      }
      if (el.closest('#view-features')) {
        return 'features';
      }
    }
    return 'guide';
  }
  let _skipUrlWrite = false;

  function _writeViewUrl(view, targetId) {
    if (_skipUrlWrite) {
      return;
    }
    try {
      writeRoute(routeFromViewTarget(view, targetId, getIdMapSync()), {
        replace: navigationId === 1,
        viewTransition: false,
      });
    } catch {}
  }

  // A user can enter through a standalone tool and open the guide later.
  let guideStarted = false;
  const _prewarmDexPage1Sprites = () => {
    if (!dexIdxReady || !isSpritePackReady()) {
      return;
    }
    for (let k = 0; k < 16 && k < DEX_IDX.length; k++) {
      const { s } = DEX_IDX[k];
      if (s) {
        void MON_IMG[s];
      }
    }
  };
  // Keep the serialized guide separate from the much smaller DOM window.
  // Two background reads at a time leave connection slots for visible assets.
  async function warmPageText(chapter, index) {
    if (innerWidth <= 768 || !canWarmGuideText()) return;
    for (const pack of _sectionPacks[chapter.id] ?? []) {
      if (guidePages?.index !== index || appState.view !== 'guide' || document.hidden) return;
      try {
        await fetchBlockPack(pack.url);
      } catch {
        // Visible requests handle retry UI.
        return;
      }
    }
  }
  function canWarmGuideText() {
    const connection = navigator.connection;
    return !(
      connection?.saveData ||
      /2g|3g/.test(connection?.effectiveType ?? '') ||
      (navigator.deviceMemory && navigator.deviceMemory <= 4)
    );
  }
  async function warmGuideText() {
    if (!canWarmGuideText() || document.hidden || appState.view !== 'guide') return;
    // The same resources are used by cold clicks, touch and keyboard opens.
    // Share the query cache with prepareModal so input can join an in-flight
    // read. Finish those four requests before filling distant text packs.
    await Promise.allSettled([ensureDexLoaded(), ensureTutorsLoaded(), ensureWildHeldLoaded(), ensureTrMonsLoaded()]);
    // Phones can warm the detail dialogs without retaining the whole book.
    if (guidePages || innerWidth <= 768) return;
    const chapters = [...document.querySelectorAll('#view-guide > .chapter')].filter((el) => guideMaps[el.id]);
    const packs = [];
    async function readNext() {
      while (appState.view === 'guide' && !document.hidden) {
        const chapter = chapters.shift();
        const url = chapter?.dataset.chunk;
        try {
          if (chapter) {
            const entries = url ? (await fetchSectionChunk(url)).packs : _sectionPacks[chapter.id];
            for (const pack of entries ?? []) packs.push(pack.url);
          } else if (packs.length) await fetchBlockPack(packs.shift());
          else return;
        } catch {
          // Visible requests own retries and error UI.
        }
      }
    }
    void readNext();
    void readNext();
  }
  // Reference pages can use individual sprite URLs. Reserve the atlas and
  // map previews for the walkthrough, even when entered from a reference.
  const startGuideData = (view) => {
    if (view === 'ref') {
      prefetch(ensureCoreLoaded, ensureDexIndexLoaded, ensureIdMapLoaded);
      return;
    }
    if (guideStarted) {
      return;
    }
    guideStarted = true;
    if (window.requestIdleCallback) window.requestIdleCallback(warmGuideText);
    else setTimeout(warmGuideText, 120);
    prefetch(ensureCoreLoaded, ensureDexIndexLoaded, ensureMapLqipLoaded, ensureIdMapLoaded);
    ensureSpritePackLoaded()
      .then(() => {
        // Keep painted sprites in place while the archive finishes loading.
        document.querySelectorAll('img[data-mon],img[data-trspr],img[data-item]').forEach((img) => {
          if (img.dataset.hyd !== '1') {
            _hydrateImgEl(img);
          } else if (
            img.src &&
            !img.src.startsWith('blob:') &&
            !img.src.endsWith('.gif') &&
            !(img.complete && img.naturalWidth > 0)
          ) {
            img.dataset.hyd = '';
            _hydrateImgEl(img);
          }
        });
        _prewarmDexPage1Sprites();
      })
      .catch(() => {});
  };
  let navigationId = 0;
  function setGuideView(view, targetId) {
    _cancelAnchorAdjust();
    cancelPendingModal();
    if (document.querySelector('#guide-modal[open]')) {
      closeGuideModal({ animate: false });
    }
    if (document.querySelector('#atlas-modal[open]')) {
      closeAtlasZoom({ animate: false });
    }
    const navigation = ++navigationId;
    const currentNavigation = () => navigation === navigationId;
    const next =
      view === 'dex' ||
      view === 'ref' ||
      view === 'profile' ||
      view === 'patcher' ||
      view === 'map' ||
      view === 'methodology' ||
      view === 'credits' ||
      view === 'features'
        ? view
        : 'guide';
    const prev = document.documentElement.dataset.view || 'guide';
    const vGuide = document.querySelector('#view-guide');
    const vRef = document.querySelector('#view-ref');
    const vDex = document.querySelector('#view-dex');
    const vProf = document.querySelector('#view-profile');
    const vPatch = document.querySelector('#view-patcher');
    const vMethod = document.querySelector('#view-methodology');
    const vCred = document.querySelector('#view-credits');
    const vFeat = document.querySelector('#view-features');
    const vMap = document.querySelector('#view-map');
    const dexBtn = document.querySelector('#tb-dex-link');
    const profBtn = document.querySelector('#tb-prof-btn');
    const patchBtn = document.querySelector('#tb-patch-btn');
    const nowTxt = document.querySelector('#hdr-now-txt');
    const nowDot = document.querySelector('#hdr-now-dot');
    const typesLink = document.querySelector('#tb-types-link');
    const refBtn = document.querySelector('#tb-ref-btn');
    if (!vGuide || !vDex) {
      return;
    }

    const prevScrollY = window.scrollY || window.pageYOffset || document.documentElement.scrollTop || 0;
    if (prev === 'guide' && next !== 'guide') {
      _savedGuideScrollY = prevScrollY;
    }

    if (next === 'profile') {
      appState.activeToolPage = resolveToolPageId(targetId);
    }
    if (next === 'guide' || next === 'ref') {
      startGuideData(next);
    }
    _scrollDir = 0;
    // Keep the destination fully opaque. Only the selected navigation icon animates.
    // Commit visibility, header dimensions and scroll in one task. A document
    // snapshot would capture the destination before its scroll is restored.
    // Discard the old highlight while the dock is still hidden. The active
    // page and scroll position are applied below before the next paint.
    if (guidePages && prev !== 'guide' && next === 'guide') {
      const fill = document.getElementById('journey-fill');
      if (fill) fill.style.width = '0%';
      for (const step of document.querySelectorAll('#journey-bar .j-step.current, #journey-bar .j-step.passed')) {
        step.classList.remove('current', 'passed');
        step.removeAttribute('aria-current');
      }
    }
    document.documentElement.dataset.view = next;
    appState.view = next;
    vGuide.hidden = next !== 'guide';
    if (vRef) {
      vRef.hidden = next !== 'ref';
    }
    vDex.hidden = next !== 'dex';
    if (vProf) {
      vProf.hidden = next !== 'profile';
    }
    if (vPatch) {
      vPatch.hidden = next !== 'patcher';
    }
    if (vMethod) {
      vMethod.hidden = next !== 'methodology';
    }
    if (vCred) {
      vCred.hidden = next !== 'credits';
    }
    if (vFeat) {
      vFeat.hidden = next !== 'features';
    }
    if (vMap) {
      vMap.hidden = next !== 'map';
    }
    if (prev !== next) {
      const destination = document.getElementById(`view-${next}`);
      if (destination) {
        destination.tabIndex = -1;
        destination.focus({ preventScroll: true });
      }
    }
    syncHeaderOffsetVar();
    requestAnimationFrame(syncHeaderOffsetVar);

    if (dexBtn) {
      const inDex = next === 'dex';
      dexBtn.classList.toggle('active', inDex);
      dexBtn.setAttribute('aria-pressed', inDex ? 'true' : 'false');
      dexBtn.title = inDex
        ? 'Viewing Volume 2 National Pokédex (click to return to Walkthrough)'
        : 'Switch to Volume 2 National Pokédex (1372 Entries)';
    }
    if (profBtn) {
      // Sync icon is LiveSync-only  -  other tools highlight via the header Tools control.
      const inSync = next === 'profile' && appState.activeToolPage === 'sync';
      profBtn.classList.toggle('active', inSync);
      profBtn.setAttribute('aria-pressed', inSync ? 'true' : 'false');
    }
    if (patchBtn) {
      const inPatch = next === 'patcher';
      patchBtn.classList.toggle('active', inPatch);
      patchBtn.setAttribute('aria-pressed', inPatch ? 'true' : 'false');
    }

    if (next === 'features') {
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && nowDot) {
        nowTxt.textContent = 'Features & Redux';
        nowDot.style.background = '#38bdf8';
        nowDot.style.boxShadow = '0 0 8px #38bdf8';
      }
      const featSubTarget = targetId?.startsWith('features-') ? targetId : '';
      if (featSubTarget) {
        requestAnimationFrame(() => {
          if (currentNavigation()) {
            scrollToAnchor(featSubTarget, { behavior: 'instant', centerIfSmall: false, updateHash: false });
          }
        });
      } else {
        window.scrollTo({ top: 0, behavior: 'instant' });
      }
      if (_isBootHydrating) {
        _finishBootHashReveal();
      }
      _writeViewUrl('features', featSubTarget || '');
    } else if (next === 'credits' || next === 'methodology') {
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && nowDot) {
        nowTxt.textContent = next === 'methodology' ? 'Redux Methodology' : 'Credits & Attributions';
        nowDot.style.background = '#fbbf24';
        nowDot.style.boxShadow = '0 0 8px #fbbf24';
      }
      const infoTarget = targetId?.startsWith(next + '-') ? targetId : '';
      const loadInfo = next === 'methodology' ? ensureMethodologyLoaded : ensureCreditsLoaded;
      loadInfo()
        .then(() => {
          if (infoTarget) {
            requestAnimationFrame(
              () =>
                currentNavigation() &&
                scrollToAnchor(infoTarget, { behavior: 'instant', centerIfSmall: false, updateHash: false }),
            );
          }
        })
        .catch(() => {});
      if (!infoTarget) {
        window.scrollTo({ top: 0, behavior: 'instant' });
      }
      if (_isBootHydrating) {
        _finishBootHashReveal();
      }
      _writeViewUrl(next, infoTarget || '');
    } else if (next === 'map') {
      // Mobile World Map page (/map)  -  the desktop modal is opened directly, not via a view
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && nowDot) {
        nowTxt.textContent = 'World Map';
        nowDot.style.background = '#ffbd31';
        nowDot.style.boxShadow = '0 0 8px #ffbd31';
      }
      window.scrollTo({ top: 0, behavior: 'instant' });
      if (_isBootHydrating) {
        _finishBootHashReveal();
      }
      _writeViewUrl('map', '');
    } else if (next === 'patcher') {
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && nowDot) {
        nowTxt.textContent = '3DS CIA & ROM Patcher';
        nowDot.style.background = '#fbbf24';
        nowDot.style.boxShadow = '0 0 8px #fbbf24';
      }
      ensurePatcherLoaded().catch(() => {});
      window.scrollTo({ top: 0, behavior: 'instant' });
      if (_isBootHydrating) {
        _finishBootHashReveal();
      }
      _writeViewUrl('patcher', '');
    } else if (next === 'profile') {
      const toolPage = appState.activeToolPage;
      const toolDef = TOOL_PAGE_BY_ID[toolPage] || null;
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && nowDot) {
        nowTxt.textContent = toolDef ? toolDef.shortTitle : 'Tools';
        nowDot.style.background = '#38bdf8';
        nowDot.style.boxShadow = '0 0 8px #38bdf8';
      }
      ensureProfileLoaded()
        .then(() => {
          if (vProf && currentNavigation()) {
            syncScrollEdgeFades(vProf);
          }
        })
        .catch(() => {});
      window.scrollTo({ top: 0, behavior: 'instant' });
      if (_isBootHydrating) {
        _finishBootHashReveal();
      }
      _writeViewUrl('profile', toolPage);
      requestAnimationFrame(() => {
        if (vProf) {
          syncScrollEdgeFades(vProf);
        }
      });
    } else if (next === 'dex') {
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && nowDot) {
        nowTxt.textContent = 'Volume 2 · National Pokédex';
        nowDot.style.background = '#34d399';
        nowDot.style.boxShadow = '0 0 8px #34d399';
      }
      if (!dexIdxReady) {
        ensureDexIndexLoaded()
          .then(() => {
            appState.dexIdxReady = true;
          })
          .catch(() => {});
      }

      if (prevScrollY > 0) {
        window.scrollTo({ top: 0, behavior: 'instant' });
      }
      if (_isBootHydrating) {
        _finishBootHashReveal();
      }
      requestAnimationFrame(() => {
        const rail = vDex.querySelector('.dex-chip-rail');
        if (rail) {
          syncScrollEdgeFades(rail.parentElement || rail);
        }
      });

      _writeViewUrl('dex', '');
    } else if (next === 'ref') {
      const cleanTgt = (targetId || '').replace(/^#/, '');
      const pageId = resolveRefPageId(cleanTgt, getIdMapSync());
      const pageDef = pageId ? REF_PAGE_BY_ID[pageId] : null;
      appState.activeRefPage = pageId;
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.add('active');
      }
      if (nowTxt && nowDot) {
        nowTxt.textContent = pageDef ? pageDef.shortTitle : 'Reference & Appendices';
        nowDot.style.background = '#a855f7';
        nowDot.style.boxShadow = '0 0 8px #a855f7';
      }
      _writeViewUrl('ref', cleanTgt || pageId || '');
      if (pageDef) {
        // Synchronously reveal the active appendix section so sub-anchor measurement never sees hidden=true before Svelte flushes
        if (vRef) {
          vRef.querySelectorAll('section[id]').forEach((s) => {
            s.hidden = s.id !== pageDef.sectionId;
          });
        }
        const secEl = document.getElementById(pageDef.sectionId);
        if (secEl) {
          secEl.hidden = false;
          if (pageDef.parityCardId) {
            secEl.dataset.parityPage = pageDef.parityCardId;
          } else if (secEl.id === 'app-parity-ref') {
            delete secEl.dataset.parityPage;
          }
        }
        const isSubAnchor = cleanTgt && cleanTgt !== pageId && cleanTgt !== pageDef.sectionId;
        window.scrollTo({ top: 0, behavior: 'instant' });
        const finishRefOpen = () => {
          if (!currentNavigation()) {
            return;
          }
          if (isSubAnchor) {
            _ensureTargetVisibleInRef(cleanTgt);
            if (cleanTgt.startsWith('tutor-') || cleanTgt.startsWith('fac-')) {
              window.dispatchEvent(new CustomEvent('bb2:ref-subtarget', { detail: { id: cleanTgt } }));
              if (_isBootHydrating) {
                _finishBootHashReveal();
              }
            } else {
              scrollToAnchor(cleanTgt, {
                behavior: 'instant',
                centerIfSmall: true,
                flashClass: 'warp-jump-hi',
                updateHash: false,
                isBoot: _isBootHydrating,
              });
            }
          } else {
            window.scrollTo({ top: 0, behavior: 'instant' });
            if (_isBootHydrating) {
              _finishBootHashReveal();
            }
          }
          if (vRef) {
            syncScrollEdgeFades(vRef);
          }
        };
        if (secEl && secEl.classList.contains('lazy-sec')) {
          hydrateSection(secEl, { skipAnchor: true, force: true })
            .then(() => requestAnimationFrame(finishRefOpen))
            .catch(finishRefOpen);
        } else {
          requestAnimationFrame(finishRefOpen);
        }
      } else {
        window.scrollTo({ top: 0, behavior: 'instant' });
        if (_isBootHydrating) {
          _finishBootHashReveal();
        }
      }
      requestAnimationFrame(() => {
        if (vRef) {
          syncScrollEdgeFades(vRef);
        }
        if (!_isBootHydrating && window._refreshJourneyBar) {
          window._refreshJourneyBar();
        }
      });
    } else {
      const openGuideTarget = () => {
        const destination = targetId || vGuide?.dataset.milestone;
        _writeViewUrl('guide', destination && destination !== 'top' && destination !== 'view-guide' ? destination : '');
        if (targetId === 'top' || targetId === 'view-guide') {
          selectGuidePage('view-guide');
          window.scrollTo({ top: 0, behavior: 'instant' });
          document.documentElement.scrollTop = 0;
          document.body.scrollTop = 0;
          // The dock retains the previous chapter while hidden. Reset it before
          // painting the cover, even when the browser delays its scroll event.
          if (!_isBootHydrating) window._refreshJourneyBar?.(true, true);
          if (_isBootHydrating) {
            _finishBootHashReveal();
          }
        } else if (targetId) {
          const isBlock =
            targetId.startsWith('zone-') ||
            targetId.startsWith('ch-') ||
            targetId.startsWith('app-') ||
            targetId.startsWith('boss-') ||
            targetId.startsWith('enc-card-') ||
            targetId.startsWith('gift-') ||
            targetId === 'join-avenue';
          scrollToAnchor(targetId, { behavior: 'instant', centerIfSmall: !isBlock, isBoot: _isBootHydrating });
        } else {
          window.scrollTo({ top: _savedGuideScrollY, behavior: 'instant' });
          if (_isBootHydrating) {
            _finishBootHashReveal();
          }
        }
        requestAnimationFrame(() => {
          _flushVisibleLazy();
          if (!_isBootHydrating && window._refreshJourneyBar) {
            window._refreshJourneyBar();
          }
        });
      };
      openGuideTarget();
      if (guidePages && prev !== 'guide' && !_isBootHydrating) window._refreshJourneyBar?.(true, true);
    }
    _lastScrollY = window.scrollY || window.pageYOffset || 0;
    _lastScrollTs = performance.now();
  }
  function toggleDexView() {
    setGuideView(document.documentElement.dataset.view === 'dex' ? 'guide' : 'dex');
  }
  function toggleProfileView() {
    const isSyncActive = document.documentElement.dataset.view === 'profile' && appState.activeToolPage === 'sync';
    if (isSyncActive) {
      setGuideView('guide');
    } else {
      setGuideView('profile', 'sync');
    }
  }
  function togglePatcherView() {
    setGuideView(document.documentElement.dataset.view === 'patcher' ? 'guide' : 'patcher');
  }
  function toggleCreditsView() {
    setGuideView(document.documentElement.dataset.view === 'credits' ? 'guide' : 'credits');
  }
  function toggleFeaturesView() {
    setGuideView(document.documentElement.dataset.view === 'features' ? 'guide' : 'features');
  }
  document.addEventListener('click', (e) => {
    if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) {
      return;
    }
    const a = e.target?.closest ? e.target.closest('a[href^="#"]') : null;
    if (!a) {
      return;
    }
    let id = (a.getAttribute('href') || '').slice(1);
    if (!id) {
      return;
    }
    if (id === 'app-grottos') {
      const spread = a.closest('.route-spread[id^="zone-"]');
      if (spread) {
        const akRows = a.closest('.ak-rows');
        const siblings = akRows ? [...akRows.querySelectorAll('a[href="#app-grottos"]')] : [];
        const idx = Math.max(0, siblings.indexOf(a));
        id = resolveGrottoAnchor(a.textContent || '', spread.id, idx);
      }
    } else if (
      id === 'app-legends' &&
      /liberty|victini|pier/i.test(a.closest('.c-dir-row, .ak-row, .wt-stage')?.textContent || a.textContent || '')
    ) {
      id = 'leg-494-0';
    }
    e.preventDefault();
    if (typeof closeAllTopMenus === 'function') {
      closeAllTopMenus();
    }
    const curView = document.documentElement.dataset.view || 'guide';
    const targetView = viewForAnchor(id);
    if (targetView === 'dex') {
      setGuideView('dex');
    } else if (targetView === curView) {
      const isBlock =
        id === 'view-guide' ||
        id === 'vol-ref' ||
        id === 'view-ref' ||
        id.startsWith('zone-') ||
        id.startsWith('ch-') ||
        id.startsWith('app-') ||
        id.startsWith('boss-') ||
        id.startsWith('enc-card-') ||
        id.startsWith('gift-') ||
        id === 'unova-backtracking' ||
        id === 'toc' ||
        id === 'trainers-school' ||
        id === 'type-chart-sec';
      scrollToAnchor(id, { behavior: scrollBehavior(), centerIfSmall: !isBlock, updateHash: true });
    } else {
      const nextTgt = id === 'view-guide' || id === 'top' ? 'top' : id === 'vol-ref' || id === 'view-ref' ? '' : id;
      setGuideView(targetView, nextTgt);
    }
  });
  function _applyRoute(route, { fromPop = false } = {}) {
    const { view, targetId } = routeToViewTarget(route);
    const curView = document.documentElement.dataset.view || 'guide';
    if (fromPop) {
      _skipUrlWrite = true;
    }
    try {
      if (guidePages && view === 'guide' && !targetId && fromPop) {
        setGuideView('guide', 'top');
      } else if (view === 'guide' && targetId && curView === 'guide') {
        scrollToAnchor(targetId, { behavior: 'instant', updateHash: false });
      } else if (
        view === 'ref' &&
        targetId &&
        curView === 'ref' &&
        route.anchor &&
        route.page === appState.activeRefPage
      ) {
        scrollToAnchor(targetId, { behavior: 'instant', updateHash: false });
      } else {
        setGuideView(view, targetId);
      }
    } finally {
      _skipUrlWrite = false;
    }
  }

  // sv-router afterLoad → deliverRoute; also flush any route that arrived before mount.
  const appliedPendingRoute = registerRouteHandler(_applyRoute);

  {
    // main.ts already rewrote legacy hashes; re-read and apply the boot URL.
    const _bootRoute = migrateLegacyHashIfNeeded();
    if (!appliedPendingRoute) _applyRoute(_bootRoute, { fromPop: false });
    if (_bootRoute.view === 'guide') startGuideData('guide');
  }

  // Two-Way Interactive TOC <-> Unova Region Map <-> Level Cap Ladder Sync
  function initTocMapSync() {
    const toc = document.querySelector('#toc');
    if (!toc || toc.dataset.tocBound) {
      return;
    }
    toc.dataset.tocBound = '1';
    // Expand button on the TOC map → full interactive World Map modal
    const mapHdr = toc.querySelector('.map-card > .map-hdr');
    if (mapHdr && !mapHdr.querySelector('.map-expand-btn')) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'map-expand-btn';
      btn.title = 'Open the full interactive World Map';
      btn.setAttribute('aria-label', 'Open the full interactive World Map');
      btn.innerHTML =
        '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 2.5h4v4M13.5 2.5 9 7M6.5 13.5h-4v-4M2.5 13.5 7 9"/></svg>';
      mapHdr.append(btn);
    }
    mapHdr?.querySelector('.map-expand-btn')?.addEventListener('click', (e) => {
      e.preventDefault();
      if (typeof window.openWorldMapModal === 'function') {
        window.openWorldMapModal('unova');
      }
    });
    const spotNum = document.querySelector('#map-spot-num');
    const spotTtl = document.querySelector('#map-spot-ttl');
    const spotSub = document.querySelector('#map-spot-sub');
    const spotCap = document.querySelector('#map-spot-cap');
    const rowsByPin = {};
    toc.querySelectorAll('.toc-ch-row[data-pin]').forEach((r) => {
      rowsByPin[r.dataset.pin] = r;
    });
    const setActivePin = (pin) => {
      toc.querySelectorAll('[data-pin].is-hi').forEach((el) => {
        el.classList.remove('is-hi');
      });
      if (!pin) {
        return;
      }
      toc.querySelectorAll(`[data-pin="${CSS.escape(pin)}"]`).forEach((el) => {
        el.classList.add('is-hi');
      });
      const r = rowsByPin[pin];
      if (r && spotNum && spotTtl && spotSub && spotCap) {
        spotNum.textContent = r.dataset.spotNum || pin;
        spotNum.style.background = r.style.getPropertyValue('--pin-c') || '#fbbf24';
        spotNum.style.color = '#fff';
        spotTtl.textContent = r.dataset.spotTtl || '';
        spotSub.textContent = r.dataset.spotSub || '';
        spotCap.textContent = r.dataset.spotCap || '';
      }
    };
    toc.querySelectorAll('[data-pin]').forEach((el) => {
      const p = el.dataset.pin;
      el.addEventListener('mouseenter', () => {
        setActivePin(p);
      });
      el.addEventListener('focus', () => {
        setActivePin(p);
      });
      el.addEventListener('mouseleave', () => {
        setActivePin('');
      });
      el.addEventListener('blur', () => {
        setActivePin('');
      });
    });
  }
  initTocMapSync();

  // Theme Toggle (Auto/System, Dark, Light  -  live OS preference tracking + persistent storage)
  const _themeMql = (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)')) || null;
  const _savePref = savePref;
  function _applyThemeMode(mode) {
    const osDark = Boolean(_themeMql && _themeMql.matches);
    const eff = mode === 'system' ? (osDark ? 'dark' : 'light') : mode;
    document.documentElement.classList.add('no-trans');
    document.documentElement.dataset.themeMode = mode;
    document.documentElement.dataset.theme = eff;
    appState.themeMode = mode;
    appState.effectiveTheme = eff;
    const mtc = document.querySelector('#meta-theme-color');
    if (mtc) {
      mtc.setAttribute('content', eff === 'dark' ? '#09090b' : '#eae6dc');
    }
    // Hand the initial inline canvas color back to the theme stylesheet.
    document.documentElement.style.removeProperty('background-color');
    syncThemeBtn();
    if (!_isBootHydrating) {
      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          document.documentElement.classList.remove('no-trans');
        }),
      );
    }
  }
  function syncThemeBtn() {
    const btn = document.querySelector('#theme-btn');
    if (!btn) {
      return;
    }
    const mode = document.documentElement.dataset.themeMode || 'system';
    const isDark = document.documentElement.dataset.theme === 'dark';
    const svgAuto =
      '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor"/></svg>';
    const svgDark =
      '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5Z"/></svg>';
    const svgLight =
      '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="8" cy="8" r="3"/><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg>';
    if (mode === 'system') {
      btn.innerHTML = `${svgAuto}<span>Auto</span>`;
      btn.title = `Theme: System (${isDark ? 'Dark' : 'Light'})  -  Click to override`;
    } else if (mode === 'dark') {
      btn.innerHTML = `${svgDark}<span>Dark</span>`;
      btn.title = 'Theme: Dark (saved)  -  Click to switch';
    } else {
      btn.innerHTML = `${svgLight}<span>Light</span>`;
      btn.title = 'Theme: Light (saved)  -  Click to switch';
    }
    btn.setAttribute('aria-pressed', isDark ? 'true' : 'false');
  }
  function toggleTheme() {
    const mode = document.documentElement.dataset.themeMode || 'system';
    const osDark = Boolean(_themeMql && _themeMql.matches);
    let next;
    if (mode === 'system') {
      next = osDark ? 'light' : 'dark';
    } else if (mode === 'dark') {
      next = osDark ? 'system' : 'light';
    } else {
      next = osDark ? 'dark' : 'system';
    }
    _savePref('bb2_guide_theme', next);
    _applyThemeMode(next);
  }
  function setThemeMode(mode) {
    const next = mode === 'dark' || mode === 'light' ? mode : 'system';
    _savePref('bb2_guide_theme', next);
    _applyThemeMode(next);
  }
  if (_themeMql) {
    const _onOsTheme = () => {
      if ((document.documentElement.dataset.themeMode || 'system') === 'system') {
        _applyThemeMode('system');
      }
    };
    if (_themeMql.addEventListener) {
      _themeMql.addEventListener('change', _onOsTheme);
    } else if (_themeMql.addListener) {
      _themeMql.addListener(_onOsTheme);
    }
  }
  _applyThemeMode(document.documentElement.dataset.themeMode || 'system');
  // Reference Parity helpers (available without loading Profile bundle)
  window.filterWildHeld = function filterWildHeld(q) {
    const s = (q || '').trim().toLowerCase();
    document.querySelectorAll('#wh-tbody tr').forEach((tr) => {
      tr.hidden = Boolean(s && !(tr.dataset.whq || '').includes(s));
    });
  };
  window.selectNatureCell = function selectNatureCell(td, name, eff) {
    document.querySelectorAll('.nat-tbl td.active').forEach((x) => {
      x.classList.remove('active');
    });
    td.classList.add('active');
    const out = document.querySelector('#nat-readout');
    if (out) {
      out.innerHTML = `<b>${esc(name)}</b>  -  ${esc(eff)}`;
    }
  };
  window.calcLoadTrainerMon = function calcLoadTrainerMon(tmk, side) {
    ensureProfileLoaded().then(() => {
      if (typeof window.calcLoadTrainerMon === 'function' && !window.calcLoadTrainerMon.__stub) {
        window.calcLoadTrainerMon(tmk, side);
      }
    });
  };
  window.calcLoadTrainerMon.__stub = true;
  window.setProfileTab = (tab) => {
    setGuideView('profile', resolveToolPageId(tab));
  };

  // Hover/focus prefetching for chapter & appendix chunks
  document.addEventListener(
    'pointerover',
    (e) => {
      const a = e.target?.closest ? e.target.closest('a[href^="#"]') : null;
      if (!a) {
        return;
      }
      const id = (a.getAttribute('href') || '').slice(1);
      if (!id) {
        return;
      }
      const sec = document.querySelector(`#${id}`);
      if (sec?.dataset?.chunk) {
        prefetchSectionChunk(sec.dataset.chunk);
      } else {
        const imap = getIdMapSync();
        const rawLoc = imap && imap[id];
        const secId = rawLoc ? String(rawLoc).split(':')[0] : '';
        if (secId) {
          const s2 = document.querySelector(`#${secId}`);
          if (s2?.dataset?.chunk) {
            prefetchSectionChunk(s2.dataset.chunk);
          }
        }
      }
    },
    { passive: true },
  );

  // Expose interactive API on window for static chapter HTML onclick handlers & Svelte components
  Object.assign(window, {
    MAPS_META,
    MOVES,
    ITEMS_DB,
    ABILITIES_DB,
    DEX,
    DEX_BY_I,
    DEX_BY_NAME,
    DEX_BY_DEXNUM,
    MON_IMG,
    TR_SPR_IMG,
    ITEM_ICONS,
    TYPES,
    TCOL,
    TYPE_EFF,
    PF_DATA,
    TRK,
    saveTrk,
    isTrk,
    esc,
    tpill,
    catImg,
    trkKeyForTid,
    getMapImg,
    getShinyImg,
    getTrainers,
    getTrainerMons,
    getBossByPidx,
    observeLazyImgs,
    hydrateImgsNow,
    hydrateSection,
    hydrateDetails,
    ensureTargetHydrated,
    ensureTargetHydratedAsync,
    scrollToAnchor,
    syncHeaderOffsetVar,
    syncScrollEdgeFades,
    showAtlasTip,
    moveAtlasTip,
    hideAtlasTip,
    pinTooltipHtml,
    getActiveMapPins,
    layoutAtlasViewport,
    setAtlasVariant,
    toggleAtlasLabels,
    toggleAtlasLayer,
    openMapLayerMenu,
    closeMapLayerMenu,
    setMapLayer,
    hiZonePin,
    hiCastelia,
    toggleCasteliaZoom,
    stepAtlasZoom,
    setAtlasZoomPct,
    fitAtlasZoom,
    toggleModalAtlasLabels,
    openAtlasZoomByZid,
    closeAtlasZoom,
    openInteriorMap,
    exitInteriorMap,
    hiModalPin,
    scrollToMapTrainer,
    scrollToMapBattleEvent,
    jumpToAtlasPin,
    scrollToMapTarget,
    scrollToMapZone,
    switchSeason,
    applyGuideSeason,
    switchLocalVar,
    switchGiftEvo,
    filterRT,
    filterTable,
    setMartCat,
    filterMarts,
    setMoveCat,
    filterMoves,
    setLegendCat,
    filterLegends,
    setTradeCat,
    filterTrades,
    setKeyItemCat,
    filterKeyItems,
    openTrainerModal,
    setTrainerStage,
    switchTrainerModalDiff,
    openDexModal,
    openStaticEncounterModal,
    openStaticFromAtlasPin,
    openTradeMonFromEl,
    openItemModal,
    openMoveModal,
    openAbilityModal,
    observePendingModal,
    closeGuideModal,
    guideModalBack,
    scrollFormBar,
    switchDexMvTab,
    toggleDexModalShiny,
    _gmFilterList,
    _gmSwitchCompTab,
    _gmSwitchTrkTab,
    jumpToGuideAnchor,
    jumpToTrainerInGuide,
    openTrackerModal,
    setTrkHideDone,
    syncTrkKey,
    syncTrkGroups,
    syncBadgeBars,
    exportTrkJson,
    importTrkJson,
    askResetAllTrk,
    cancelResetAllTrk,
    confirmResetAllTrk,
    resetAllTrk,
    updateTrackerBtn,
    toggleBossBadge,
    showGuideToast,
    hideGuideToast,
    setDifficulty,
    applyDiffScaling,
    syncDiffBtns,
    setStarter,
    syncStarterBtns,
    previewGiftChoice,
    claimGiftChoice,
    hydrateGiftChoices,
    closeAllTopMenus,
    toggleTopMenu,
    toggleRefMenu,
    closeRefMenu,
    viewForAnchor,
    setGuideView,
    toggleDexView,
    toggleProfileView,
    togglePatcherView,
    toggleCreditsView,
    toggleFeaturesView,
    __bb2EnsureMethodology: ensureMethodologyLoaded,
    __bb2EnsureCredits: ensureCreditsLoaded,

    toggleTheme,
    setThemeMode,
    __bb2InitTypeChart: initTypeChart,
    __bb2InitTocMapSync: initTocMapSync,
    __bb2HydrateImgEl: _hydrateImgEl,
    __bb2SyncTrkRoot: _syncTrkRoot,
    __bb2FinishBootHashReveal: _finishBootHashReveal,
    __bb2EnsureProfile: ensureProfileLoaded,
    __bb2GetProfileDeps: () => ({
      PF_DATA,
      DEX,
      DEX_BY_I,
      DEX_BY_NAME,
      DEX_BY_DEXNUM,
      MON_IMG,
      ITEM_ICONS,
      MOVES,
      ITEMS_DB,
      ABILITIES_DB,
      TYPES,
      TCOL,
      TYPE_EFF,
      TRK,
      saveTrk,
      updateTrackerBtn,
      syncTrkRoot: _syncTrkRoot,
      syncTrkKey,
      syncBadgeBars,
      esc,
      tpill,
      catImg,
      getTrainers,
      getTrainerMons,
      getScaledMon,
      getShinyImg,
      openDexModal,
      openStaticEncounterModal,
      openTradeMonFromEl,
      openTrainerModal,
      openItemModal,
      setGuideView,
      scrollToAnchor,
      showGuideToast,
      setDifficulty,
      setStarter,
      trkKeyForTid,
    }),
  });

  onDexIdxReady(() => {
    computeTrkTotals();
    updateTrackerBtn();
    appState.dexIdxReady = true;
    _prewarmDexPage1Sprites();
  });
  onDexReady(() => {
    appState.dexIdxReady = true;
    appState.dexReady = true;
    updateTrackerBtn();
  });
  // Pre-warm full Pokédex + sprite pack on hover/touch of the topbar Pokédex button
  const _dexBtn = document.querySelector('#tb-dex-link');
  if (_dexBtn && !navigator.connection?.saveData) {
    const prewarmDex = () => {
      ensureDexIndexLoaded().catch(() => {});
      ensureSpritePackLoaded().catch(() => {});
      ensureDexLoaded().catch(() => {});
    };
    _dexBtn.addEventListener('focus', prewarmDex, { once: true });
    _dexBtn.addEventListener('pointerenter', prewarmDex, { once: true, passive: true });
    _dexBtn.addEventListener('touchstart', prewarmDex, { once: true, passive: true });
  }

  // On constrained devices and before idle warmup, start shared reads on intent.
  const warmDetail = (event) => {
    if (navigator.connection?.saveData || !(event.target instanceof Element)) return;
    if (event.type === 'pointerover' && _isFastScrolling && event.target.closest('#view-guide')) return;
    const target = event.target.closest(
      '[data-trainer-link],[data-trmon],[data-dex],[data-static-id],[data-move-link]',
    );
    if (!target || target.contains(event.relatedTarget)) return;
    if (target.hasAttribute('data-trainer-link')) {
      if (!trMonsReady) prefetch(ensureTrMonsLoaded);
      return;
    }
    if (target.hasAttribute('data-trmon') && !trMonsReady) prefetch(ensureTrMonsLoaded);
    if (target.matches('.enc-chip[data-dex]') && event.pointerType !== 'touch') prepareEncounter(target);
    if (!dexReady) prefetch(ensureDexLoaded);
    if (!target.hasAttribute('data-move-link') && (!getTutorsSync() || !getWildHeldSync())) {
      Effect.runFork(Effect.all([Effect.ignore(loadTutors), Effect.ignore(loadWildHeld)], parallel));
    }
  };
  for (const event of ['pointerover', 'focusin']) document.addEventListener(event, warmDetail, { passive: true });

  const warm = () => {
    if (guideStarted && document.documentElement.dataset.diff && document.documentElement.dataset.diff !== 'normal') {
      ensureTrMonsLoaded()
        .then(() => {
          applyDiffScaling(document);
        })
        .catch(() => {});
    }
    const hasSavedProfile = (() => {
      try {
        return Boolean(
          localStorage.getItem('bb2_redux_livesync_host') ||
          localStorage.getItem('bb2_ls_host_v1') ||
          (appState.view !== 'patcher' &&
            (localStorage.getItem('bb2_redux_profile_v1') || localStorage.getItem('bb2_pf_v1'))),
        );
      } catch {
        return false;
      }
    })();
    const hasLiveParam =
      /(?:lanWssUrl|lanWss|wss|cloudWs|cloud|token|livesync|sync|host)=/i.test(location.search + location.hash) ||
      Boolean(window.POKEBW_LIVESYNC_WS);
    if (hasSavedProfile || hasLiveParam) {
      ensureProfileLoaded().catch(() => {});
    }
  };
  if ('requestIdleCallback' in window) {
    requestIdleCallback(warm, { timeout: 2200 });
  } else {
    setTimeout(warm, 1200);
  }
}

export function onIntroChunkMounted(root) {
  if (!root) {
    return;
  }
  const bootHash = (location.hash || '').slice(1);
  if (typeof window.__bb2InitTypeChart === 'function') {
    window.__bb2InitTypeChart();
  }
  if (typeof window.__bb2InitTocMapSync === 'function') {
    window.__bb2InitTocMapSync();
  }
  if (!bootHash && typeof window.hydrateImgsNow === 'function') {
    // Synchronously hydrate above-the-fold boot images before paint so Cover sprites never flash shimmer.
    const vh = window.innerHeight || 900;
    const aboveFold = root.querySelectorAll('img[data-mon],img[data-map],img[data-trspr],img[data-item]');
    for (let i = 0; i < aboveFold.length; i++) {
      const r = aboveFold[i].getBoundingClientRect();
      if (r.top < vh + 600) {
        if (typeof window.__bb2HydrateImgEl === 'function') {
          window.__bb2HydrateImgEl(aboveFold[i]);
        }
      }
    }
  }
  if (typeof window.observeLazyImgs === 'function') {
    window.observeLazyImgs(root);
  }
  if (typeof window.syncTrkGroups === 'function') {
    window.syncTrkGroups(root);
  }
  if (typeof window.hydrateGiftChoices === 'function') {
    window.hydrateGiftChoices();
  }
  upgradeWhereMapLinks(root).catch(() => {});
  if (typeof window.syncDiffBtns === 'function') {
    window.syncDiffBtns();
  }
  if (typeof window.applyDiffScaling === 'function') {
    window.applyDiffScaling(document);
  }
  if (typeof window.syncStarterBtns === 'function') {
    window.syncStarterBtns();
  }
  if (typeof window.syncBadgeBars === 'function') {
    window.syncBadgeBars();
  }
  if (typeof window.applyGuideSeason === 'function') {
    window.applyGuideSeason(root);
  }
  if (typeof window.syncScrollEdgeFades === 'function') {
    window.syncScrollEdgeFades(root);
  }
  if (window._refreshJourneyBar) {
    requestAnimationFrame(() => window._refreshJourneyBar());
  }
  // The router owns the initial landing. Mounting the intro must never
  // start another scroll or release the pending route's loading state.
}
