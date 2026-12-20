import { Effect } from 'effect';
import { normalizeKey } from '../text-utils';
import { canonicalTrainerId, trainerLevel } from '../level-caps-data';
import { scrollBehavior } from '../guide-motion';
import { load, optional, parallel } from '../tasks';
import { resolveRouteGate, resolveRouteGatePin } from '../route-gates';
import { warpAngle, warpLabel } from '../warp-label';
import { encounterHint } from '../atlas-statics';
import { encounterStatRange, movesAtLevel } from '../static-encounters';
import { formatGenderBadgeHtml } from '../profile/battle-wire';
import { isElement, isHtmlElement } from '../dom-guards';
import type { BattleCard, DexEntry, Difficulty, EvoEdge, MoveRow, TrainerMon, TrainerRec, ViewId } from '../types';
import {
  TYPES,
  TCOL,
  CAT_LBL,
  TYPE_EFF,
  REF_SEC_SET,
  MON_IMG,
  ITEM_ICONS,
  getShinyImg,
  isSpritePackReady,
  ensureSpritePackLoaded,
  replaceUiEmojis,
  esc,
  tpill,
  catImg,
} from '../assets';
import {
  MAPS_META,
  MOVES,
  ITEMS_DB,
  ABILITIES_DB,
  EVO_EDGES,
  EVO_PARENTS,
  DEX_IDX,
  DEX_BY_I,
  coreReady,
  dexIdxReady,
  dexReady,
  trMonsReady,
  ensureDexIndexLoaded,
  ensureDexLoaded,
  getTrainers,
  getTrainerMons,
  getIdMapSync,
} from '../data';
import { getWildHeldSync } from '../extras-data';
import { isRefSubAnchor, isToolAnchor } from '../page-routes';
import { STAT_LABELS, getFormatMeta, formatNatureHint, computeTeamScouting, speedNotes } from '../trainer-dossier';
import type { DossierMonInput } from '../trainer-dossier';
import { computeStickyHeaderOffset } from '../sticky-scroll';
import { buildBossScoutingInnerHtml, refreshBossScoutingBars } from './index';
import type { BossScoutingReport, EditorialScoutingContext } from './index';
import { DIFF_INDEX, isDifficulty, routeGateMaps, trainerProgress } from './engine-context';
import type {
  GuideDomRoot,
  GuideMapPin,
  GuideTeamMember,
  RenderTeamCardsOptions,
  ScaledTrainerMon,
  ScrollAnchorOpts,
  ScrollEdgeSnap,
  TeamCardScouting,
  TradeMonFields,
} from './engine-context';

export function sanitizeTrainerLabel(s: string | undefined): string {
  return String(s || '')
    .replaceAll('\u246d', '♂')
    .replaceAll('\u246e', '♀');
}

export function _trkUiIc(name: string, cls?: string): string {
  return `<svg class="ui-ic${cls ? ` ${cls}` : ''}" aria-hidden="true"><use href="#ic-${name}"/></svg>`;
}

export function getDiffMult(): number {
  const d = document.documentElement.dataset['diff'];
  if (d === 'challenge') {
    return 1;
  }
  if (d === 'easy') {
    return -1;
  }
  return 0;
}

export function getScaledMon(
  tm: ScaledTrainerMon | TrainerMon,
  diffOverride?: string,
  stage?: string,
): ScaledTrainerMon;
export function getScaledMon(tm: null | undefined, diffOverride?: string, stage?: string): null | undefined;
export function getScaledMon(
  tm: ScaledTrainerMon | TrainerMon | null | undefined,
  diffOverride?: string,
  stage: string | undefined = trainerProgress.get(canonicalTrainerId(Number(tm?.tid))),
): ScaledTrainerMon | null | undefined {
  if (!tm) {
    return tm;
  }
  const scaledTm = tm as ScaledTrainerMon;
  const rawDiff = isDifficulty(diffOverride) ? diffOverride : document.documentElement.dataset['diff'];
  const d: Difficulty = isDifficulty(rawDiff) ? rawDiff : 'normal';
  const dIdx = DIFF_INDEX[d];
  const dd = scaledTm.dd || 0;
  const effLv = trainerLevel(Number(scaledTm.tid), scaledTm.lv || 1, dd, d, stage);
  const tr3 = scaledTm.tr3?.[dIdx];
  if (!tr3 && effLv === scaledTm.lv && !scaledTm.challenge) {
    return scaledTm;
  }
  const bs = scaledTm.bs || [0, 0, 0, 0, 0, 0];
  const nat: string = tr3 ? tr3[0] : scaledTm.nat;
  const pi: number = tr3 ? tr3[1] : scaledTm.pi;
  const mi: number = tr3 ? tr3[2] : scaledTm.mi;
  const iv: number[] = tr3 ? tr3[3] : scaledTm.iv || [0, 0, 0, 0, 0, 0];
  const ev: number[] = tr3 ? tr3[4] : scaledTm.ev || [0, 0, 0, 0, 0, 0];
  const st: number[] = [];
  for (let i = 0; i < 6; i++) {
    const bsi = bs[i] ?? 0;
    const ivi = iv[i] ?? 0;
    const evi = ev[i] ?? 0;
    let v: number;
    if (i === 0) {
      v = bsi === 1 ? 1 : Math.floor(((2 * bsi + ivi + Math.floor(evi / 4)) * effLv) / 100) + effLv + 10;
    } else {
      v = Math.floor(((2 * bsi + ivi + Math.floor(evi / 4)) * effLv) / 100) + 5;
      if (i === pi) {
        v = Math.floor((v * 110) / 100);
      } else if (i === mi) {
        v = Math.floor((v * 90) / 100);
      }
    }
    st.push(v);
  }
  const scaledMd = scaledTm.md
    ? String(scaledTm.md).replaceAll(
        /\b(Ace\s+Lv\s+)(\d+)\b/gi,
        (_, pre: string, n: string) => pre + trainerLevel(Number(scaledTm.tid), Number.parseInt(n, 10), dd, d, stage),
      )
    : scaledTm.md;
  return Object.assign({}, scaledTm, dIdx === 2 ? scaledTm.challenge : undefined, {
    lv: effLv,
    baseLv: scaledTm.lv,
    lvDelta: effLv - scaledTm.lv,
    md: scaledMd,
    st,
    nat,
    pi,
    mi,
    iv,
    ev,
  });
}
export function renderBattleMove(
  mid: number | string,
  mv: MoveRow | undefined,
  types: ReadonlyArray<number>,
  compact = false,
): string {
  if (!mv) {
    return '';
  }
  const isVar = mv[3] === 1;
  const bp = mv[3] > 1 ? mv[3] : isVar ? 'Var' : ' - ';
  const bpCls = isVar ? ' is-var' : mv[3] <= 0 ? ' is-dash' : '';
  const acc = mv[4] >= 1 && mv[4] <= 100 ? `${mv[4]}%` : ' - ';
  const accCls = acc === ' - ' ? ' is-dash' : mv[4] < 95 ? ' is-risky' : '';
  const isStab = mv[2] !== 0 && types.includes(mv[1]);
  const typeName = TYPES[mv[1]] || 'Normal';
  const typeSlug = typeName.toLowerCase();
  const stabStar = isStab
    ? '<span class="trm-stab-star text-milestone-fg text-[10px] leading-none shrink-0" title="1.5× Same-Type Attack Bonus" aria-label="STAB">★</span>'
    : '';
  const priority = Number(mv[9] ?? 0);
  const rank = priority > 0 ? `+${priority}` : String(priority);
  const priorityTag = priority
    ? ` <small class="font-mono text-[9.5px] font-bold text-muted-foreground tabular-nums" title="Move priority ${rank}" aria-label="Priority ${rank}">${rank}</small>`
    : '';
  const mvTip = `${mv[0]} · Priority ${rank} · ${TYPES[mv[1]] || ''} ${CAT_LBL[mv[2]] || ''} · BP ${bp} · Acc ${acc} · PP ${mv[5] || ' - '}${mv[6] ? `\n${mv[6]}` : ''}`;
  if (compact) {
    return `<button type="button" data-move-link="${Number(mid)}" title="${esc(mvTip)}">${tpill(mv[1])}${catImg(mv[2])}<span>${esc(mv[0])}${priorityTag}</span></button>`;
  }
  return `<div class="trm-mv" role="button" tabindex="0" data-move-link="${mid}" title="${esc(mvTip)}"><span class="v2-mv-bar tp-${typeSlug}" aria-label="${esc(typeName)}"></span><span class="trm-mv-nm inline-flex items-center gap-1 min-w-0 font-semibold text-foreground"><span class="trm-mv-txt">${esc(mv[0])}</span>${priorityTag}${stabStar}</span>${catImg(mv[2])}<span class="trm-mv-bp${bpCls}">${bp}</span><span class="trm-mv-acc${accCls}">${acc}</span></div>`;
}

export function renderTeamCards(
  mons: ReadonlyArray<BattleCard | GuideTeamMember>,
  scouting: TeamCardScouting,
  { highlightTmk, activeDiff, fmtMeta, compact = false }: RenderTeamCardsOptions,
): string {
  const _trCalcSvg =
    '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="14.5 17.5 3 6 3 3 6 3 17.5 14.5"/><line x1="13" y1="19" x2="19" y2="13"/><line x1="16" y1="16" x2="20" y2="20"/><line x1="19" y1="21" x2="21" y2="19"/><polyline points="14.5 6.5 18 3 21 3 21 6 17.5 9.5"/><line x1="5" y1="14" x2="9" y2="18"/><line x1="7" y1="17" x2="4" y2="20"/><line x1="3" y1="19" x2="5" y2="21"/></svg>';
  const tailwind = mons.some(({ tm }) => tm.mvs?.includes(366));
  const trickRoom = mons.some(({ tm }) => tm.mvs?.includes(433));
  const stickyWeb = mons.some(({ tm }) => tm.mvs?.includes(564));
  const spanAceCard = mons.length >= 3 && mons.length % 2 === 1;

  return mons
    .map(({ k, tm, p }, idx) => {
      if (!p) {
        return '';
      }
      const cautions: string[] = [];
      if (tm.mvs?.some((id) => [78, 86, 137, 609].includes(id))) {
        cautions.push('Paralysis can halve Speed');
      }
      if (['double', 'triple', 'multi'].includes(fmtMeta.key) && tm.mvs?.some((id) => [57, 89, 435].includes(id))) {
        cautions.push('Spread damage can hit adjacent allies');
      }
      const isHi = Boolean(highlightTmk && k === highlightTmk);
      const isAce = mons.length > 1 && idx === mons.length - 1;
      const isSpanAce = isAce && spanAceCard;
      const spr =
        (tm.sh ? getShinyImg(p.s) || MON_IMG[p.s] : MON_IMG[p.s]) ||
        'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
      const firstType = p.t?.[0];
      const monTint = firstType !== undefined && TCOL[firstType] ? TCOL[firstType] : fmtMeta.accent;
      const abKey = normalizeKey(tm.ab);
      const itKey = normalizeKey(tm.it);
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
        ? `<div class="trm-slot is-link" role="button" tabindex="0" data-ab-link="${esc(abKey)}" title="${esc(abTip)}"><span class="trm-slot-lbl font-mono text-[8px] font-bold uppercase tracking-[.08em] text-muted-foreground leading-[1]">Ability</span><span class="trm-slot-val"><span class="trm-slot-txt whitespace-nowrap overflow-hidden text-ellipsis min-w-0 flex-1 [transition:color_.12s]">${esc(tm.ab)}</span><span class="trm-slot-chev" aria-hidden="true">›</span></span></div>`
        : `<div class="trm-slot"><span class="trm-slot-lbl font-mono text-[8px] font-bold uppercase tracking-[.08em] text-muted-foreground leading-[1]">Ability</span><span class="trm-slot-val is-none"> - </span></div>`;
      const itSlot = tm.it
        ? `<div class="trm-slot is-link" role="button" tabindex="0" data-item-link="${esc(itKey)}" title="${esc(itTip)}"><span class="trm-slot-lbl font-mono text-[8px] font-bold uppercase tracking-[.08em] text-muted-foreground leading-[1]">Held Item</span><span class="trm-slot-val">${itIc}<span class="trm-slot-txt whitespace-nowrap overflow-hidden text-ellipsis min-w-0 flex-1 [transition:color_.12s]">${esc(tm.it)}</span><span class="trm-slot-chev" aria-hidden="true">›</span></span></div>`
        : `<div class="trm-slot"><span class="trm-slot-lbl font-mono text-[8px] font-bold uppercase tracking-[.08em] text-muted-foreground leading-[1]">Held Item</span><span class="trm-slot-val is-none">None</span></div>`;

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
        ? '<span class="trm-badge trm-badge-shiny" title="Guaranteed Shiny in battle!">Shiny</span>'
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
          ? `<div class="trm-stats grid grid-cols-[repeat(6,_minmax(0,_1fr))] gap-px bg-[var(--border)] border border-border rounded-[4px] overflow-hidden font-mono tabular-nums" aria-label="Battle Stats">${STAT_LABELS.map(
              (lbl, si) => {
                const val = tm.st[si] ?? ' - ';
                const bs = (tm.bs && tm.bs[si]) || (p.st && p.st[si]) || 0;
                const iv = tm.kind === 'static' ? '0–31' : (tm.iv?.[si] ?? 0);
                const ev = (tm.ev && tm.ev[si]) || 0;
                const isP = si === tm.pi;
                const isM = si === tm.mi;
                const cls = isP ? ' is-plus' : isM ? ' is-minus' : '';
                const arrow = isP ? '+' : isM ? '−' : '';
                const evHtml = `<span class="trm-st-ev${ev > 0 ? '' : ' is-empty'}"${ev > 0 ? '' : ' aria-hidden="true"'}>${ev > 0 ? `+${ev}` : '&nbsp;'}</span>`;
                return (
                  `<div class="trm-st-cell${cls}" title="${lbl}: ${val} (Base ${bs} · IV ${iv} · EV ${ev})">` +
                  `<span class="trm-st-lbl font-mono text-[8px] font-bold uppercase tracking-[.05em] text-muted-foreground">${lbl}${arrow}</span>` +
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
          ? `<div class="trm-card-wk mt-auto pt-1.5 border-t border-border flex items-center gap-1.5 min-w-0"><span class="trm-wk-k">Weak</span><div class="trm-wk-list flex items-center gap-1 flex-wrap min-w-0">${monDef.weakAll
              .map(
                (w) =>
                  `<span class="trm-wk-chip${w.mult >= 3.5 ? ' is-4x' : ''}" title="${esc(TYPES[w.ti])}: ${w.mult}× damage taken">${tpill(w.ti)}${w.mult >= 3.5 ? '<b>4×</b>' : ''}</span>`,
              )
              .join('')}</div></div>`
          : `<div class="trm-card-wk mt-auto pt-1.5 border-t border-border flex items-center gap-1.5 min-w-0"><span class="trm-wk-k">Weak</span><span class="trm-wk-none text-[10px] font-bold text-emerald-600">No direct weaknesses</span></div>`;

      const slotBadge =
        tm.kind === 'static'
          ? ''
          : `<span class="trm-slot-num absolute top-0 left-0 z-1 py-0.5 px-[4.5px] [border-bottom-right-radius:3px] bg-[var(--card)] border-r border-b border-border font-mono text-[7.5px] font-bold tracking-[.06em] leading-[1] text-muted-foreground tabular-nums" title="${idx === 0 && mons.length > 1 ? 'Lead Pokémon' : isAce ? 'Ace Pokémon' : `Team Slot #${idx + 1}`}">${idx === 0 && mons.length > 1 ? 'LEAD' : `#${idx + 1}`}</span>`;

      const ability =
        compact && tm.ab
          ? `<button type="button" data-ab-link="${abKey}" title="${esc(abTip)}"><svg class="ui-ic size-3" aria-hidden="true"><use href="#ic-dna"/></svg>${esc(tm.ab)}</button>`
          : '';
      const item =
        compact && tm.it
          ? `<button type="button" data-item-link="${itKey}" title="${esc(itTip)}">${itIc}${esc(tm.it)}</button>`
          : '';
      const gBadge = formatGenderBadgeHtml(
        tm.gender ?? tm.g,
        'absolute bottom-[2px] right-[3px] text-[9px]! pointer-events-none z-1',
      );
      const identityBlock =
        `<div class="trm-card-top flex items-center gap-2.5 min-w-0">` +
        `<div class="trm-mon-ped" style="--mon-tcol:${monTint}">${slotBadge}<img class="trm-mon-spr" src="${spr}" width="52" height="52" alt="${esc(p.n)}">${gBadge}</div>` +
        `<div class="trm-mon-info flex-1 min-w-0 flex flex-col gap-1">` +
        `<div class="trm-mon-nm"><span class="trm-mon-name whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(p.n)}</span><span class="trm-lv-pill${lvCls}" title="${esc(lvTitle)}">Lv&nbsp;${tm.lv}</span>${aceTag}${shTag}${hiTag}</div>` +
        `<div class="trm-mon-sub flex items-center gap-[5px] flex-wrap text-[10.5px] text-muted-foreground font-semibold leading-[1.2]"><span class="trm-mon-types">${p.t.map(tpill).join('')}</span>${tm.kind === 'static' ? '' : `<span class="tabular-nums">${esc([speedNotes(tm as Parameters<typeof speedNotes>[0], stickyWeb, tailwind, trickRoom), ...cautions].join(' · '))}</span>`}${compact ? ability + item : `<span class="trm-bst-row basis-full flex items-center gap-1.5 flex-wrap"><span class="trm-bst whitespace-nowrap tabular-nums">BST <b>${p.st?.[6] ?? ''}</b></span><span class="trm-sub-dot w-[3px] h-[3px] rounded-[50%] bg-[var(--border)] shrink-0" aria-hidden="true"></span>${natHtml}</span>`}</div>` +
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
          `<div class="trm-card trm-card-ace trm-card-span${isHi ? ' trm-card-hi' : ''}${tm.sh ? ' shiny-card' : ''}" role="button" tabindex="0" data-trmon="${esc(k)}" data-card-mode="${esc(activeDiff)}">` +
          `<div class="trm-span-left">${identityBlock}${statsHtml}<div class="trm-loadout grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-px bg-[var(--border)] border border-border rounded-[4px] overflow-hidden">${abSlot}${itSlot}</div>${weakHtml}</div>` +
          `<div class="trm-span-right justify-start gap-1.5"><div class="trm-mv-hdr grid grid-cols-[minmax(0,_1fr)_42px_32px_36px] gap-2 py-1.5 px-3.5 font-mono text-[9px] font-bold uppercase tracking-[.08em] text-muted-foreground"><span>Moveset</span><span>Cat</span><span>Pwr</span><span>Acc</span></div><div class="trm-mvs flex flex-col border border-border rounded-[4px] overflow-hidden bg-[var(--card)]">${mvHtml}</div></div>` +
          `</div>`
        );
      }

      return (
        `<div class="trm-card${isAce ? ' trm-card-ace' : ''}${isHi ? ' trm-card-hi' : ''}${tm.sh ? ' shiny-card' : ''}" ${tm.kind === 'static' ? tm.action || '' : `role="button" tabindex="0" data-trmon="${esc(k)}" data-card-mode="${esc(activeDiff)}"`}>${
          tm.kind === 'static' ? `<div class="text-xs font-bold text-muted-foreground">${esc(tm.location)}</div>` : ''
        }${identityBlock}${
          statsHtml
        }<div class="trm-loadout grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-px bg-[var(--border)] border border-border rounded-[4px] overflow-hidden">${abSlot}${itSlot}</div>` +
        `<div class="trm-mvs flex flex-col border border-border rounded-[4px] overflow-hidden bg-[var(--card)]">${mvHtml}</div>${
          weakHtml
        }</div>`
      );
    })
    .join('');
}

// Team cards and Mega Stone previews only need stats, types and the sprite key.
export function summaryFor(id: number | string): DexEntry | undefined {
  return DEX_BY_I[Number(id)] ?? DEX_IDX.find((entry) => entry.i === Number(id));
}

export function trainerParty(tr: TrainerRec, mode?: string): GuideTeamMember[] {
  const all = getTrainerMons();
  const party: GuideTeamMember[] = [];
  for (const k of tr.k || []) {
    const mon = all[k];
    if (!mon) {
      continue;
    }
    party.push({ k, tm: getScaledMon(mon, mode), p: summaryFor(mon.i) });
  }
  return party;
}

export function renderTrainerCards(
  id: number,
  mode: Difficulty,
  { compact = false }: { compact?: boolean } = {},
): string {
  const tr = getTrainers()[id];
  if (!tr) {
    return '';
  }
  const mons = trainerParty(tr, mode);
  return renderTeamCards(mons, computeTeamScouting(mons, TYPES, TYPE_EFF, false), {
    compact,
    activeDiff: mode,
    fmtMeta: getFormatMeta(tr.f),
  });
}

export function tpillSm(ti: number): string {
  const name = TYPES[ti];
  return name
    ? `<i class="t-img-sm t-bg-${name.toLowerCase()}" role="img" aria-label="${esc(name)}" title="${esc(name)}"></i>`
    : '';
}

export const _bossScoutingCache = new Map<string, BossScoutingReport>();

export function _editorialScoutingCtx(dataReady: boolean, activeDiff?: Difficulty): EditorialScoutingContext {
  const rawDiff = document.documentElement.dataset['diff'];
  const diff: Difficulty = activeDiff ?? (rawDiff === 'easy' || rawDiff === 'challenge' ? rawDiff : 'normal');
  return {
    dataReady,
    activeDiff: diff,
    getTrainer: (tidStr) => getTrainers()[tidStr],
    getTrainerParty: trainerParty,
    types: TYPES,
    typeEff: TYPE_EFF,
    renderTypePillSm: tpillSm,
    scoutingCache: _bossScoutingCache,
  };
}

export function _buildBossScoutingInnerHtml(
  tidStr: string,
  paneMode: 'normal' | 'challenge',
  activeDiff: Difficulty,
  dataReady: boolean,
): string {
  return buildBossScoutingInnerHtml(tidStr, paneMode, _editorialScoutingCtx(dataReady, activeDiff));
}

export function _refreshBossScoutingBars(root?: GuideDomRoot): void {
  const ready = coreReady && (dexIdxReady || dexReady) && trMonsReady;
  if (!ready) {
    return;
  }
  refreshBossScoutingBars(root || document, _editorialScoutingCtx(true));
}

const MAP_LAYER_ICON: Readonly<Record<string, string>> = {
  event: 'icon-[lucide--zap]',
  special: 'icon-[lucide--star]',
  item: 'icon-[lucide--package]',
  hidden: 'icon-[lucide--sparkles]',
  later: 'icon-[lucide--waves]',
  trainer: 'icon-[lucide--swords]',
  grotto: 'icon-[lucide--trees]',
  interior: 'icon-[lucide--door-open]',
  warp: 'icon-[lucide--arrow-right]',
  gymroute: 'icon-[lucide--route]',
  labels: 'icon-[lucide--tag]',
};

export function _mapLayerMenuRow(k: string, lbl: string, on: boolean): string {
  const iconCls = MAP_LAYER_ICON[k] ?? 'icon-[lucide--layers]';
  const cleanLbl = lbl.replace(/^[^\p{L}\p{N}]+\s*/u, '').trim() || lbl.trim();
  return (
    `<label class="mlp-row atlas-layer-chip mlp-${k}">` +
    `<input type="checkbox" class="sr-only"${on ? ' checked' : ''} onchange="setMapLayer('${k}',this.checked)">` +
    `<span class="mlp-dot" aria-hidden="true"></span>` +
    `<span class="${iconCls} mlp-ic size-3 shrink-0" aria-hidden="true"></span>` +
    `<span class="mlp-lbl">${esc(cleanLbl)}</span>` +
    `</label>`
  );
}

export function _typeDefRowHtml(lbl: string, tip: string, cls: string, arr: number[]): string {
  return arr.length > 0
    ? `<div class="bp-eff-row flex items-start gap-[7px] py-px px-0 [border-bottom:0] flex-nowrap"><span class="bp-eff-tag ${cls}" title="${tip}">${lbl}</span><div class="bp-eff-chips flex flex-wrap gap-1 items-center min-w-0 pt-px">${arr.map(tpill).join('')}</div></div>`
    : '';
}

export function _shortTrName(s: string | undefined): string {
  let x = sanitizeTrainerLabel(s).trim();
  x = x
    .replaceAll(/\s*\([^)]*\)/g, '')
    .replace(/\s*[ - –-]\s+.*$/, '')
    .trim();
  return x.length > 24 ? `${x.slice(0, 22).trim()}…` : x;
}

export function _shortTrLoc(s: string | undefined): string {
  let x = String(s || '').trim();
  x = x
    .replaceAll(/\s*\([^)]*\)/g, '')
    .replace(/\s*[ - –]\s+.*$/, '')
    .replace(/\s*·\s*Sub-Area\s*\/\s*Interior/i, '')
    .trim();
  const parts = x.split(/\s*·\s*/);
  x = parts[0] || x;
  return x.length > 22 ? `${x.slice(0, 20).trim()}…` : x;
}

export function _wordBoundPrefix(a: string, b: string): boolean {
  return a === b || a.startsWith(`${b} `) || a.startsWith(`${b}(`) || a.startsWith(`${b} - `) || a.startsWith(`${b},`);
}

export function _wordBoundIn(hay: string, needle: string): boolean {
  let idx = hay.indexOf(needle);
  while (idx !== -1) {
    const before = idx === 0 ? ' ' : (hay[idx - 1] ?? ' ');
    const after = idx + needle.length >= hay.length ? ' ' : (hay[idx + needle.length] ?? ' ');
    if (!/[a-z0-9]/.test(before) && !/[a-z0-9]/.test(after)) {
      return true;
    }
    idx = hay.indexOf(needle, idx + 1);
  }
  return false;
}

export function _normItemDesc(s: string | undefined): string {
  return String(s || '')
    .toLowerCase()
    .replaceAll(/[^a-z0-9]+/g, ' ')
    .trim();
}

export function _renderBkRow(lbl: string, got: number, tot: number, cls?: string): string {
  const bp = tot > 0 ? Math.min(100, Math.round((got / tot) * 100)) : 0;
  return (
    `<div class="trk-bk-row flex flex-col gap-0.5"><div class="trk-bk-top"><span>${esc(lbl)}</span><span>${got.toLocaleString()} / ${tot.toLocaleString()}</span></div>` +
    `<div class="trk-bk-bar h-[5px] bg-slate-200 rounded-full overflow-hidden"><div class="trk-bk-fill${cls ? ` ${cls}` : ''}" style="width:${bp}%"></div></div></div>`
  );
}

export function _getWindowScrollY(): number {
  return window.scrollY || window.pageYOffset || document.documentElement.scrollTop || document.body.scrollTop || 0;
}

export function _prewarmDexAssets(): void {
  ensureDexIndexLoaded().catch(() => {});
  ensureSpritePackLoaded().catch(() => {});
  ensureDexLoaded().catch(() => {});
}

export function filterWildHeld(q?: HTMLInputElement | string | null): void {
  const rawQ = typeof q === 'string' ? q : q?.value || '';
  const s = rawQ.trim().toLowerCase();
  document.querySelectorAll('#wh-tbody tr').forEach((tr) => {
    if (isHtmlElement(tr)) {
      tr.hidden = Boolean(s && !(tr.dataset['whq'] || '').includes(s));
    }
  });
}

export function selectNatureCell(td: Element, name: string, eff: string): void {
  document.querySelectorAll('.nat-tbl td.active').forEach((x) => {
    x.classList.remove('active');
  });
  td.classList.add('active');
  const out = document.querySelector('#nat-readout');
  if (out) {
    out.innerHTML = `<b>${esc(name)}</b>  -  ${esc(eff)}`;
  }
}

export function _clearShimmerWhenReady(el: HTMLImageElement | null | undefined): void {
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

export function _findFollowingAnchor(el: Element | null): Element | null {
  let cand = el ? el.nextElementSibling : null;
  while (cand?.getBoundingClientRect().height === 0) {
    cand = cand.nextElementSibling;
  }
  if (!cand && el) {
    const hostSec = el.closest?.('section');
    let secCand = hostSec ? hostSec.nextElementSibling : null;
    while (secCand?.getBoundingClientRect().height === 0) {
      secCand = secCand.nextElementSibling;
    }
    cand = secCand;
  }
  return cand || null;
}

export function getNavBarHeight(): number {
  const tb = document.querySelector('#guide-topbar') || document.querySelector('.topbar');
  return tb ? Math.floor(tb.getBoundingClientRect().height) : 44;
}

export function getRibbonHeight(): number {
  const qx = document.querySelector('.qx-ribbon');
  return qx ? Math.floor(qx.getBoundingClientRect().height) : 0;
}

export function getJourneyHeight(): number {
  const jd = document.querySelector('#journey-dock');
  return jd ? Math.floor(jd.getBoundingClientRect().height) : 0;
}

export function getScrollBottomPad(): number {
  const lsBar = document.querySelector<HTMLElement>('#ls-live-bar');
  const hasBar = Boolean(lsBar && !lsBar.hidden && lsBar.getBoundingClientRect().height > 0);
  return hasBar ? 76 : 52;
}

export function _clearVBlockSkeleton(el: HTMLElement | null | undefined): void {
  if (!el || el.dataset['vbMounted'] === '1' || el.dataset['vbLoading'] === '1') {
    return;
  }
  if (el.dataset['vbSkel'] === '1') {
    el.textContent = '';
    delete el.dataset['vbSkel'];
    el.classList.remove('is-skel-vis');
    el.removeAttribute('aria-busy');
  }
}

export function parseCard(html: string): DocumentFragment {
  const template = document.createElement('template');
  template.innerHTML = replaceUiEmojis(html);
  return template.content;
}

export function _clearCachedIndexAndReload(): void {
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

export function _isEditableTarget(t: EventTarget | null): boolean {
  return Boolean(isElement(t) && t.closest('input, textarea, select, [contenteditable=""], [contenteditable="true"]'));
}

export function _anyOverlayOpen(): boolean {
  return Boolean(document.querySelector('.is-open[class*="modal"], dialog[open], [aria-modal="true"]:not([hidden])'));
}

export function _pageMaxScrollY(): number {
  const se = document.scrollingElement || document.documentElement;
  return Math.max(0, se.scrollHeight - window.innerHeight);
}

export function cleanPin(s: string | undefined | null): string {
  return String(s || '');
}

export function _routeGateTipHtml(
  gate: NonNullable<ReturnType<typeof resolveRouteGate>>,
  codeTag = '',
  heading = gate.gateTitle,
): string {
  const cleanHeading = heading.replace(/^\s*(?:\uD83D\uDEAA|\u26E9\uFE0F?)\s*/u, '').trim() || gate.gateTitle;
  return (
    `<div>${codeTag}<b>${esc(cleanHeading)}</b></div>` +
    `<div class="mt-0.5 font-mono text-[9.5px] font-bold uppercase tracking-[0.06em] text-milestone-fg">Jump to ${esc(gate.nextTitle)}</div>` +
    (gate.contentsSummary
      ? `<div class="mt-[3px] text-muted-foreground text-[10.5px]">Inside gate: ${esc(gate.contentsSummary)}</div>`
      : '') +
    '<div class="mt-0.5 text-[9.5px] text-muted-foreground">Alt / Shift+Click or hold to open gate interior</div>'
  );
}

export function grottoOrdinalInZone(pins: ReadonlyArray<GuideMapPin>, idx: number): number {
  let n = -1;
  for (let i = 0; i <= idx; i++) {
    if (pins[i]?.k === 'grotto') {
      n++;
    }
  }
  return Math.max(0, n);
}

export function atlasPinItemKey(p: GuideMapPin | null | undefined): string {
  const itNm = p?.it || (p?.its?.length && p.its[0]?.[1]) || '';
  if (!itNm) {
    return '';
  }
  return normalizeKey(itNm);
}

export function warpArrow(x: number, y: number, label: string | undefined): string {
  return `<span aria-hidden="true" class="pointer-events-none icon-[lucide--arrow-right] size-[18px]" style="rotate:${warpAngle(x, y, label ?? '')}deg"></span>`;
}

export function _applyFilterRT(box: Element | null | undefined): void {
  if (!box) {
    return;
  }
  const q = (box.querySelector<HTMLInputElement>('.rt-search')?.value || '').trim().toLowerCase();
  const fmt = box.querySelector<HTMLSelectElement>('.rt-fmt-sel')?.value || '';
  box.querySelectorAll<HTMLElement>('.rt-card').forEach((c) => {
    const okQ = !q || (c.dataset['q'] || '').includes(q);
    const okF = !fmt || c.dataset['fmt'] === fmt;
    c.style.display = okQ && okF ? '' : 'none';
  });
}

export function initTypeChart(): void {
  const tbl = document.querySelector<HTMLElement>('#type-chart');
  if (!tbl || tbl.dataset['tcBound']) {
    return;
  }
  tbl.dataset['tcBound'] = '1';
  let active: string | null = null;
  tbl.addEventListener('click', (e) => {
    const th = isElement(e.target) ? e.target.closest<HTMLElement>('th.tc-row, th.tc-col') : null;
    if (!th) {
      return;
    }
    const isRow = th.classList.contains('tc-row');
    const ti = th.dataset['ti'] || '';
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

export function sbarColor(v: number): string {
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

export function calcStatRange(base: number, lv: number, isHp: boolean): [number, number] {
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

export function formatGenderHtml(gr: number): string {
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

export function renderEvoNodeHtml(pidx: number, curI: number, edge: EvoEdge | null, showBase: boolean): string {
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
      const normCond = normalizeKey(cond);
      for (const ek of Object.keys(whData.evoItems)) {
        if (normCond.includes(ek)) {
          effIk = ek;
          break;
        }
      }
    }
    const evoEntry = effIk ? whData?.evoItems?.[effIk] : undefined;
    const evoHint = evoEntry ? evoEntry[1] : '';
    const ic = effIk && ITEM_ICONS[effIk] ? `<img src="${ITEM_ICONS[effIk]}" alt="">` : isMega ? '<span>◆</span>' : '';
    const reqCls = isMega ? 'evo-req mega-req' : 'evo-req';
    const itemAttr =
      effIk && ITEMS_DB[effIk]
        ? ` class="${reqCls} clk-inline" role="button" tabindex="0" data-item-link="${esc(effIk)}" title="Click for item location &amp; price: ${esc(cond)}${evoHint ? ` · ${esc(evoHint)}` : ''}"`
        : ` class="${reqCls}" title="${esc(cond)}${evoHint ? ` · Where to find: ${esc(evoHint)}` : ''}"`;
    reqHtml = `<div${itemAttr}>${ic}<span class="evo-req-txt min-w-0">${esc(cond)}</span></div>`;
  } else if (showBase) {
    reqHtml = `<div class="evo-req evo-req-base">BASE</div>`;
  }
  return (
    `<div class="evo-node${curCls}${megaCls}" role="button" tabindex="0" data-dex="${mon.i}" title="Click to view ${esc(mon.n)}">${
      reqHtml
    }<div class="evo-body">` +
    `<img class="evo-spr w-13 h-13 object-contain [image-rendering:pixelated] shrink-0" src="${spr}" alt="${esc(mon.n)}">` +
    `<div class="evo-info">` +
    `<div class="evo-meta-row flex items-center justify-between gap-1"><span class="evo-num">${numTag}</span><span class="evo-bst text-[9px] font-extrabold text-slate-600 bg-slate-100 rounded-[5px] py-px px-[5px] whitespace-nowrap">BST ${mon.st?.[6] ?? ''}</span></div>` +
    `<div class="evo-nm text-[12px] font-black text-slate-900 leading-[1.18] whitespace-nowrap overflow-hidden text-ellipsis">${esc(mon.n)}</div>` +
    `<div class="evo-types">${mon.t.map(tpill).join('')}</div>` +
    `</div></div></div>`
  );
}

export function renderEvoConnHtml(edge: EvoEdge | undefined): string {
  const isMega = edge?.[3];
  return `<div class="evo-conn${isMega ? ' mega-conn' : ''}" aria-hidden="true"><span class="ui-ic icon-[lucide--arrow-right] size-3.5" aria-hidden="true"></span></div>`;
}

export function _hasEvoFamily(pidx: number): boolean {
  const roots = new Set<number>();
  const seenUp = new Set<number>();
  const stack: number[] = [pidx];
  while (stack.length > 0) {
    const cur = stack.pop();
    if (cur === undefined || seenUp.has(cur)) {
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

export function _shortDexFormLabel(fullNm: string, baseNm: string): string {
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

export function renderDexNavBars(_p?: DexEntry, _tm?: ScaledTrainerMon | null): string {
  return '';
}

export function formSlot([current = '', ...others]: string[], classes = ''): string {
  const variants = new Set(others);
  variants.delete(current);
  variants.delete('');
  if (!variants.size && !current) {
    return '';
  }
  const layer = (html: string, hidden: boolean) =>
    `<div class="min-w-0 [grid-area:1/1] ${classes}"${hidden ? ' inert aria-hidden="true" style="visibility:hidden"' : ''}>${html}</div>`;
  return `<div class="grid min-w-0">${layer(current, false)}${[...variants].map((html) => layer(html, true)).join('')}</div>`;
}

export function _resetModalScroll(gm: Element | null, gmBody: Element | null, targetTop?: number | null): void {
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

export function scrollFormBar(btn: Element | null | undefined, dir: number): void {
  const bar = btn?.closest('.dex-form-bar');
  const trk = bar?.querySelector('.dex-form-track');
  if (!trk) {
    return;
  }
  const step = Math.max(160, Math.round(trk.clientWidth * 0.65));
  trk.scrollBy({ left: dir * step, behavior: scrollBehavior() });
}

export function _setScrollEdgeAttr(node: Element | null | undefined, k: string, on: boolean): void {
  if (!node) {
    return;
  }
  if (on) {
    if (node.getAttribute(k) !== '1') {
      node.setAttribute(k, '1');
    }
  } else if (node.hasAttribute(k)) {
    node.removeAttribute(k);
  }
}

export function revealDexTab(tab: Element | null | undefined): void {
  const rail = tab?.parentElement;
  if (!tab || !rail || rail.scrollWidth <= rail.clientWidth) {
    return;
  }
  const bounds = rail.getBoundingClientRect();
  const item = tab.getBoundingClientRect();
  const offset =
    item.left < bounds.left + 16 ? item.left - bounds.left - 16 : Math.max(0, item.right - bounds.right + 16);
  if (offset) {
    rail.scrollLeft += offset;
  }
}

export function renderStaticCard(
  { id, level }: Readonly<{ id: number; level: number }>,
  zone: string,
  marker: string,
): string {
  const p = DEX_BY_I[id];
  if (!p) {
    return '';
  }
  const baseSt = p.st || [];
  const card: BattleCard = {
    p: { s: p.s, n: p.n, t: p.t, st: baseSt },
    tm: {
      kind: 'static',
      lv: level,
      bs: baseSt,
      ab: p.ab?.[0] ?? '',
      st: baseSt.slice(0, 6).map((base, index) => encounterStatRange(base, level, index === 0).join('–')),
      mvs: movesAtLevel(p.ls || [], level),
      location: `Static encounter · ${marker} · ${zone} ${encounterHint(id, level, zone)}`.trim(),
      action: `data-static-id="${id}" data-level="${level}" data-zone="${esc(zone)}"`,
    },
  };
  const team = [card];
  const scoutingInput: DossierMonInput = {
    k: '',
    p,
    tm: {
      i: p.i,
      lv: level,
      dd: 0,
      tr: '',
      md: '',
      f: '',
      tid: 0,
      ab: p.ab?.[0] ?? '',
      it: '',
      nat: '',
      pi: -1,
      mi: -1,
      iv: [0, 0, 0, 0, 0, 0],
      ev: [0, 0, 0, 0, 0, 0],
      bs: baseSt,
      st: [0, 0, 0, 0, 0, 0],
      mvs: [...card.tm.mvs],
    },
  };
  return renderTeamCards(team, computeTeamScouting([scoutingInput], TYPES, TYPE_EFF, false), {
    fmtMeta: getFormatMeta('', false),
  });
}

export function dexKicker(
  tm:
    | Readonly<{ kind?: string; isEgg?: boolean; cat?: string; title?: string; tr: string; md: string; nat?: string }>
    | null
    | undefined,
  category?: string,
): string {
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
    return `${sanitizeTrainerLabel(tm.tr || 'ACTIVE PARTY').toUpperCase()} · ${String(tm.nat || 'HARDY').toUpperCase()}`;
  }
  return `${sanitizeTrainerLabel(tm.tr).toUpperCase()} · ${tm.md.toUpperCase()}`;
}

export function tradeIvsToDisplay(raw: ReadonlyArray<number | string> | null | undefined): number[] {
  const iv = (raw || []).map((n) => Number(n) || 0);
  while (iv.length < 6) {
    iv.push(0);
  }
  return [iv[0] ?? 0, iv[1] ?? 0, iv[2] ?? 0, iv[4] ?? 0, iv[5] ?? 0, iv[3] ?? 0];
}

export function calcTradeStats(
  bs: ReadonlyArray<number>,
  iv: ReadonlyArray<number>,
  ev: ReadonlyArray<number>,
  lv: number,
  pi: number,
  mi: number,
): number[] {
  const st: number[] = [];
  for (let i = 0; i < 6; i++) {
    const bsi = bs[i] ?? 0;
    const ivi = iv[i] ?? 0;
    const evi = ev[i] ?? 0;
    let v: number;
    if (i === 0) {
      v = bsi === 1 ? 1 : Math.floor(((2 * bsi + ivi + Math.floor(evi / 4)) * lv) / 100) + lv + 10;
    } else {
      v = Math.floor(((2 * bsi + ivi + Math.floor(evi / 4)) * lv) / 100) + 5;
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

export function scrapeTradeMonFields(el: HTMLElement): TradeMonFields {
  const card = el.closest?.('.trc-card, .tr-card, .gift-page.is-trade');
  const lvFromPill = Number(
    (/Lv\.?\s*(\d+)/i.exec(el.querySelector?.('.gp-lv-pill')?.textContent || '') || [])[1] || 0,
  );
  const lv = Number(el.dataset['tradeLv']) || lvFromPill || 0;
  let nat = (el.dataset['tradeNat'] || '').trim();
  let ab = (el.dataset['tradeAb'] || '').trim();
  let item = (el.dataset['tradeItem'] || '').trim();
  let loc = (el.dataset['tradeLoc'] || '').trim();
  let ivRaw = (el.dataset['tradeIvs'] || '')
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
    if (!nat && !el.dataset['tradeNat']) {
      const abLine = card.querySelector('.gp-ab-line')?.textContent || '';
      const m = /·\s*([A-Za-z]+)(?:\s*·|$)/.exec(abLine);
      if (m?.[1]) {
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

export function viewForAnchor(id: string | null | undefined): ViewId {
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
  const _imapSec = _imap && _imap[id] ? String(_imap[id]).split(':')[0] || '' : '';
  if (REF_SEC_SET.has(id) || (_imapSec && REF_SEC_SET.has(_imapSec))) {
    return 'ref';
  }
  const el = document.getElementById(id);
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

export const _prewarmDexPage1Sprites = (): void => {
  if (!dexIdxReady || !isSpritePackReady()) {
    return;
  }
  for (let k = 0; k < 16 && k < DEX_IDX.length; k++) {
    const entry = DEX_IDX[k];
    if (entry?.s) {
      void MON_IMG[entry.s];
    }
  }
};

export function getTopbarHeight(): number {
  const hdr = document.querySelector('#site-header');
  if (hdr) {
    const h = Math.floor(hdr.getBoundingClientRect().height);
    if (h > 0) {
      return h;
    }
  }
  return getNavBarHeight() + getRibbonHeight() + getJourneyHeight();
}

export function routeGateTooltipHtml(currentZid: number | string, gateZid: number | string, heading?: string): string {
  const gate = resolveRouteGate(Number(currentZid), Number(gateZid), routeGateMaps);
  if (!gate) {
    return '';
  }
  return _routeGateTipHtml(gate, '', heading || gate.gateTitle);
}

export function pinTooltipHtml(p: GuideMapPin | null | undefined, zid?: number | string): string {
  if (!p) {
    return '';
  }
  const lbl = cleanPin(p.l);
  const sub = cleanPin(p.s);
  const codeTag = p.c
    ? `<span class="inline-flex items-center justify-center min-w-[22px] h-[18px] px-1 rounded-[3px] border border-border bg-surface-elevated font-mono text-[9.5px] font-bold text-foreground mr-1.5 align-middle">${esc(p.c)}</span>`
    : '';
  if (p.k === 'event') {
    return `<div>${codeTag}<b>${esc(lbl)}</b></div>${
      sub ? `<div class="mt-[3px] text-muted-foreground">${esc(sub)}</div>` : ''
    }${
      p.ea
        ? `<div class="mt-1 font-mono text-[9.5px] font-bold uppercase tracking-[0.06em] text-milestone-fg">Click to jump to story beat</div>`
        : ''
    }`;
  }
  if (p.k === 'static' || p.k === 'gift') {
    return `<div>${codeTag}<b>${esc(lbl)}</b></div>${
      sub ? `<div class="mt-[3px] text-muted-foreground">${esc(sub)}</div>` : ''
    }<div class="mt-1 font-mono text-[9.5px] font-bold uppercase tracking-[0.06em] text-milestone-fg">Click for encounter moveset</div>`;
  }
  if (p.k === 'trainer') {
    const warning = getTrainers()[String(p.id)]?.tough;
    return (
      (warning ? `<span class="tough-badge mb-1">${esc(warning.label)}</span>` : '') +
      `<div>${codeTag}<b>${esc(sanitizeTrainerLabel(lbl))}</b> <span class="font-mono text-[10px] text-muted-foreground">(${esc(p.f || 'SINGLE')} · Ace&nbsp;Lv&nbsp;${p.a || '?'})</span></div>` +
      `<div class="mt-[3px] text-muted-foreground">${esc(p.t || 'Overworld Trainer')}</div>` +
      `<div class="mt-1 font-mono text-[9.5px] text-muted-foreground">Facing ${esc(p.d || '•')} · <span class="text-milestone-fg font-bold">Click for trainer team</span></div>`
    );
  }
  const _pinItemNm = p.it || (p.its?.length && p.its[0]?.[1]) || '';
  const _itemClickHint = _pinItemNm
    ? '<div class="mt-1 font-mono text-[9.5px] font-bold uppercase tracking-[0.06em] text-milestone-fg">Click for item details</div>'
    : '';
  if (p.k === 'item') {
    return (
      `<div>${codeTag}<b>Item Pickup:</b> ${esc(lbl)}</div>` +
      (sub ? `<div class="mt-0.5 text-muted-foreground text-[10.5px]">${esc(sub)}</div>` : '') +
      _itemClickHint
    );
  }
  if (p.k === 'hidden') {
    return (
      `<div>${codeTag}<b>Hidden Item:</b> ${esc(lbl)}</div>` +
      (sub ? `<div class="mt-0.5 text-muted-foreground text-[10.5px]">${esc(sub)}</div>` : '') +
      _itemClickHint
    );
  }
  if (p.k === 'later') {
    const kindTxt = p.ok === 'hidden' ? 'Hidden Item (Dowsing Machine)' : 'Item Pickup';
    return (
      `<div>${codeTag}<b>Return Later (${esc(p.hm || 'HM')}):</b> ${esc(lbl)}</div>` +
      `<div class="mt-[3px] text-muted-foreground text-[10.5px]">${kindTxt} · Unlocks ${esc(p.hc || 'later chapter')}</div>${
        _itemClickHint
      }`
    );
  }
  if (p.k === 'postgame') {
    return (
      `<div>${codeTag}<b>Return Later (Postgame):</b> ${esc(lbl)}</div>` +
      `<div class="mt-[3px] text-muted-foreground text-[10.5px]">Unlocks ${esc(p.unlock || 'Chapter 10 · Postgame')}</div>${
        _itemClickHint
      }`
    );
  }
  if (p.k === 'grotto') {
    return `<div>${codeTag}<b>Hidden Grotto Entrance</b></div><div class="mt-0.5 text-muted-foreground text-[10.5px]">Check Appendix B for Hidden Ability spawns &amp; loot.</div><div class="mt-1 font-mono text-[9.5px] font-bold uppercase tracking-[0.06em] text-milestone-fg">Click to jump to Appendix B</div>`;
  }
  if (p.k === 'interior' || (p.k === 'warp' && p.iz)) {
    const gate = zid !== undefined && zid !== null ? resolveRouteGatePin(Number(zid), p, routeGateMaps) : null;
    if (gate) {
      return _routeGateTipHtml(gate, codeTag, lbl);
    }
    const im = MAPS_META !== undefined && p.iz ? MAPS_META[String(p.iz)] : null;
    const ttl = im ? im.t : lbl.replace(/^[→←↑↓➜]\s*/, '');
    return `<div>${codeTag}<b>${esc(lbl)}</b></div>${
      im && im.t && !lbl.includes(im.t) ? `<div class="mt-0.5 text-muted-foreground">${esc(ttl)}</div>` : ''
    }${
      sub ? `<div class="mt-[3px] text-muted-foreground text-[10.5px]">${esc(sub)}</div>` : ''
    }<div class="mt-1 font-mono text-[9.5px] font-bold uppercase tracking-[0.06em] text-milestone-fg">${im?.ba ? 'Jump to gym layout' : 'Click to open interior map'}</div>`;
  }
  const warpLbl = lbl.replace(/^[→←↑↓➜]\s*/, '');
  return `<div><b>Exit / Warp:</b> ${esc(warpLbl)}</div>${
    p.tl
      ? `<div class="mt-1 font-mono text-[9.5px] font-bold uppercase tracking-[0.06em] text-milestone-fg">${warpLbl.includes(p.tl) ? 'Jump to destination' : `Jump to ${esc(warpLabel(p.tl))}`}</div>`
      : ''
  }`;
}

export function renderEvoSubtree(pidx: number, curI: number, visited: Set<number>, inEdge: EvoEdge | null): string {
  if (visited.has(pidx) || !DEX_BY_I[pidx]) {
    return '';
  }
  visited.add(pidx);
  const nodeHtml = renderEvoNodeHtml(pidx, curI, inEdge || null, !inEdge);
  const edges = (EVO_EDGES[String(pidx)] || []).filter((e) => DEX_BY_I[e[0]] && !visited.has(e[0]));
  if (edges.length === 0) {
    return nodeHtml;
  }
  if (edges.length === 1 && edges[0]) {
    return nodeHtml + renderEvoConnHtml(edges[0]) + renderEvoSubtree(edges[0][0], curI, visited, edges[0]);
  }
  const allLeaf = edges.every(
    (e) => !(EVO_EDGES[String(e[0])] || []).some((ce) => DEX_BY_I[ce[0]] && !visited.has(ce[0])),
  );
  const isWide = edges.length >= 4 && allLeaf;
  const wideCls = isWide ? ' wide' : '';
  const leadConn = isWide ? renderEvoConnHtml(edges[0]) : '';
  const branchRows: string = edges
    .map(
      (e) =>
        `<div class="evo-branch-row flex items-center gap-0">${renderEvoConnHtml(e)}${renderEvoSubtree(e[0], curI, new Set(visited), e)}</div>`,
    )
    .join('');
  return `${nodeHtml + leadConn}<div class="evo-branches${wideCls}">${branchRows}</div>`;
}

export function _applyScrollEdge(snap: ScrollEdgeSnap): void {
  const { el, shell, hasT, hasB, hasL, hasR, isFormTrack, formOv } = snap;
  if (isFormTrack) {
    const bar = el.closest('.dex-form-bar');
    if (bar) {
      if (bar.classList.contains('is-overflow') !== formOv) {
        bar.classList.toggle('is-overflow', formOv);
      }
      const bL = bar.querySelector<HTMLButtonElement>('.dex-form-nav[data-fdir="-1"]');
      const bR = bar.querySelector<HTMLButtonElement>('.dex-form-nav[data-fdir="1"]');
      if (bL && bL.disabled !== !hasL) {
        bL.disabled = !hasL;
      }
      if (bR && bR.disabled !== !hasR) {
        bR.disabled = !hasR;
      }
    }
  }
  if (shell) {
    if (shell.style.getPropertyValue('--sc-top')) {
      shell.style.removeProperty('--sc-top');
    }
    if (shell.classList.contains('has-thead')) {
      shell.classList.remove('has-thead');
    }
    if (el.classList.contains('has-thead')) {
      el.classList.remove('has-thead');
    }
  }
  _setScrollEdgeAttr(el, 'data-sf-t', hasT);
  _setScrollEdgeAttr(el, 'data-sf-b', hasB);
  _setScrollEdgeAttr(el, 'data-sf-l', hasL);
  _setScrollEdgeAttr(el, 'data-sf-r', hasR);
  if (shell) {
    _setScrollEdgeAttr(shell, 'data-sf-t', hasT);
    _setScrollEdgeAttr(shell, 'data-sf-b', hasB);
    _setScrollEdgeAttr(shell, 'data-sf-l', hasL);
    _setScrollEdgeAttr(shell, 'data-sf-r', hasR);
  }
}

export function _ensureDcCta(cta: Element | null): Element | null {
  if (!isHtmlElement(cta)) {
    return null;
  }
  let ctaLbl = cta.querySelector('.dc-cta-lbl');
  if (!ctaLbl) {
    const idle = cta.dataset['ctaIdle'] || (cta.textContent || '').trim() || 'Select';
    if (!cta.dataset['ctaIdle']) {
      cta.dataset['ctaIdle'] = idle;
    }
    cta.innerHTML = `${_trkUiIc('check', 'dc-cta-check')} <span class="dc-cta-lbl"></span>`;
    ctaLbl = cta.querySelector('.dc-cta-lbl');
  } else {
    const check = cta.querySelector('.dc-cta-check, .ui-ic');
    if (check) {
      check.classList.add('dc-cta-check');
      check.classList.remove('ui-ic-emerald', 'ui-ic-red', 'ui-ic-amber');
    }
  }
  return ctaLbl;
}

export function getStickyHeaderOffset(el?: Element | null): number {
  return computeStickyHeaderOffset(getTopbarHeight(), el ?? null);
}

export function renderEvoChain(pidx: number): string {
  // Walk up EVO_PARENTS to find root ancestor(s) of this evolutionary line
  const roots = new Set<number>();
  const seenUp = new Set<number>();
  const stack: number[] = [pidx];
  while (stack.length > 0) {
    const cur = stack.pop();
    if (cur === undefined || seenUp.has(cur)) {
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

export function _computeAnchorY(el: Element, opts?: ScrollAnchorOpts): number {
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
