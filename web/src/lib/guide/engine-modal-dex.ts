import { normalizeKey } from '../text-utils';
import { encounterHint } from '../atlas-statics';
import {
  encounterStatRange,
  staticChoices,
  staticGuideAnchor,
  staticLocation,
  movesAtLevel,
} from '../static-encounters';
import { resolveWhereMapTarget, whereMapAttr } from '../where-map';
import { isHtmlElement } from '../dom-guards';
import type { DexEntry } from '../types';
import {
  TYPES,
  TYPE_EFF,
  MON_IMG,
  TR_SPR_IMG,
  ITEM_ICONS,
  getShinyImg,
  isShinyPackReady,
  ensureShinyPackLoaded,
  replaceUiEmojis,
  hasRomAnimation,
  loadRomAnimation,
  resolveAnimatedSpriteUrl,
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
  EVO_EDGES,
  EVO_PARENTS,
  DEX,
  DEX_BY_I,
  DEX_BY_NAME,
  DEX_BY_DEXNUM,
  coreReady,
  dexReady,
  trMonsReady,
  getIdMapSync,
  getTrainers,
  getTrainerMons,
  getBossByPidx,
} from '../data';
import { isTrk } from '../state.svelte';
import { getTutorsSync, getWildHeldSync } from '../extras-data';
import { resolveDexSpecialAnchor } from '../specific-anchors';
import { formatNatureHint } from '../trainer-dossier';
import { findNatureId, getNatureMultipliers } from '../damage-calc';
import { formatGenderBadgeHtml, formatGenderLabel } from '../profile/battle-wire';
import { buildDexEditorialArtToggleHtml, resolveDexEditorialArt } from './index';
import { isModalOpen } from './engine-context';
import type {
  DexSheetResult,
  GuideDexEntry,
  GuideEngineContext,
  ModalDexController,
  ModalHistoryEntry,
  RomAnimData,
  RomAnimState,
  ScaledTrainerMon,
  StaticEncounterOpts,
} from './engine-context';
import {
  _ensureDcCta,
  _hasEvoFamily,
  _shortDexFormLabel,
  _shortTrLoc,
  _shortTrName,
  _typeDefRowHtml,
  calcStatRange,
  calcTradeStats,
  cleanPin,
  dexKicker,
  formSlot,
  formatGenderHtml,
  getScaledMon,
  renderDexNavBars,
  renderEvoChain,
  revealDexTab,
  sanitizeTrainerLabel,
  sbarColor,
  scrapeTradeMonFields,
  tradeIvsToDisplay,
} from './engine-renderers';

function renderDexFlavor(formRaw: DexEntry): string {
  const form = formRaw as GuideDexEntry;
  const prov = form.dg ? `Pokémon ${esc(form.dg)}` : 'Pokédex Entry';
  const catLine = `<div class="dex-flavor-cat"><span class="dex-flavor-src">${prov}</span></div>`;
  const descLine = form.ds
    ? `<p class="dex-flavor-txt">“${esc(form.ds)}”</p>`
    : '<p class="dex-flavor-txt text-muted-foreground!">No Pokédex entry recorded for this form.</p>';
  return catLine + descLine;
}

export function createModalDexController(ctx: GuideEngineContext): ModalDexController {
  const mstate = ctx.modalState;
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

  // Share one grid cell across forms. Only the selected content is exposed,
  // but the tallest variant sizes the cell at the current width and locale.

  function typeDefContent(p: DexEntry): { weakHtml: string; resHtml: string; abBox: string } {
    const g4: number[] = [];
    const g2: number[] = [];
    const gh: number[] = [];
    const gq: number[] = [];
    const g0: number[] = [];
    for (let atk = 0; atk < TYPES.length; atk++) {
      let mult = 1;
      for (const def of p.t) {
        mult *= TYPE_EFF[atk]?.[def] ?? 1;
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
    const weakRows =
      _typeDefRowHtml('4×', 'Quadruple damage taken', 'bp-eff-4x', g4) +
      _typeDefRowHtml('2×', 'Double damage taken', 'bp-eff-2x', g2);
    const resRows =
      _typeDefRowHtml('½×', 'Half damage taken', 'bp-eff-half', gh) +
      _typeDefRowHtml('¼×', 'Quarter damage taken', 'bp-eff-qtr', gq) +
      _typeDefRowHtml('0×', 'Immune  -  no damage taken', 'bp-eff-0x', g0);
    const weakHtml = `<div class="bp-eff-col-hdr is-weak">Weaknesses</div>${weakRows || '<div class="bp-eff-none">None</div>'}`;
    const resHtml = `<div class="bp-eff-col-hdr is-res">Resistances &amp; Immunities</div>${
      resRows || '<div class="bp-eff-none">None</div>'
    }`;
    const abNotes: string[] = [];
    const defNotesMap: Record<string, string> = DEF_AB_NOTES;
    (p.ab || []).forEach((a) => {
      if (!a || a === '--') {
        return;
      }
      const ak = normalizeKey(a);
      const note = defNotesMap[ak];
      if (note && !abNotes.includes(note)) {
        abNotes.push(note);
      }
    });
    const abBox =
      abNotes.length > 0
        ? `<div class="bp-eff-ab flex items-center gap-1.5 text-[11px] text-foreground bg-[var(--surface-elevated)] [border-top:1px_solid_var(--border)] [border-left:0] [border-right:0] [border-bottom:0] rounded-none py-2 px-3 mt-0 leading-[1.35]">⚡ <span><b>Ability:</b> ${abNotes.map(esc).join(' · ')}</span></div>`
        : '';
    return { weakHtml, resHtml, abBox };
  }

  function renderTypeDefTable(forms: DexEntry[]): string {
    const panels = forms.map(typeDefContent);
    const column = (key: 'weakHtml' | 'resHtml') =>
      `<div class="bp-eff-col p-3 min-w-0">${formSlot(
        panels.map((panel) => panel[key]),
        'flex flex-col gap-1.5',
      )}</div>`;
    return (
      `<div class="bp-eff-box bp-def-box flex-none shrink-0 flex flex-col overflow-visible"><div class="bp-eff-grid flex-none">` +
      column('weakHtml') +
      column('resHtml') +
      `</div>${formSlot(panels.map((panel) => panel.abBox))}</div>`
    );
  }

  const GIFT_STATUS_CLS: Record<string, string> = { active: ' is-live', ended: ' is-ended' };
  const GIFT_STATUS_TXT: Record<string, string> = { active: 'LIVE', ended: 'Ended' };
  const COMPOUND_EYES_PCT: Record<number, string> = { 50: '60%', 5: '20%', 1: '5%' };

  function renderDexSheet(
    rawP: DexEntry,
    tm: ScaledTrainerMon | null | undefined,
    activeTab: string,
    initShiny = Boolean(tm?.sh),
  ): DexSheetResult {
    const p = rawP as GuideDexEntry;
    const snames = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
    const isGift = Boolean(tm?.kind === 'gift');
    const isStatic = Boolean(tm?.kind === 'static');
    const isEncounterMon = isGift || isStatic;
    const isFixedTm = Boolean(tm && !isEncounterMon && Array.isArray(tm.st));
    const evTot = isFixedTm && tm ? (tm.ev || []).reduce((a, b) => a + b, 0) : 0;
    const statRows = snames
      .map((sn, i) => {
        const v = (tm && Array.isArray(tm.bs) ? tm.bs[i] : p.st?.[i]) ?? 0;
        const pct = Math.min(100, Math.round((v / 180) * 100));
        if (isFixedTm && tm) {
          const nCls = i === tm.pi ? ' st-plus' : i === tm.mi ? ' st-minus' : '';
          const nArr = i === tm.pi ? '+' : i === tm.mi ? '−' : '';
          const evI = tm.ev?.[i] ?? 0;
          const ivI = tm.iv?.[i] ?? 0;
          const ivEv = evI > 0 ? `<b>${evI}&nbsp;EV</b> · ${ivI}&nbsp;IV` : `${ivI}&nbsp;IV`;
          return (
            `<tr><td><b>${sn}</b></td><td class="num"><b>${v}</b></td>` +
            `<td class="w-[38%]"><div class="sbar-track h-[9px] bg-slate-100 rounded-full overflow-hidden"><div class="sbar-fill" style="width:${pct}%;background:${sbarColor(v)}"></div></div></td>` +
            `<td class="num st-act${nCls}">${tm.st[i] ?? ''}${nArr}</td><td class="num st-ivev">${ivEv}</td></tr>`
          );
        }
        if (isEncounterMon && tm) {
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
    const statThead =
      isFixedTm && tm
        ? `<tr><th>Stat</th><th class="num">Base</th><th>Distribution</th><th class="num">Lv&nbsp;${tm.lv}</th><th class="num">EV / IV</th></tr>`
        : isEncounterMon && tm
          ? `<tr><th>Stat</th><th class="num">Base</th><th>Distribution</th><th class="num">Lv&nbsp;${tm.lv || 1}</th><th class="num">Lv 100</th></tr>`
          : `<tr><th>Stat</th><th class="num">Base</th><th>Distribution</th><th class="num">Lv 50</th><th class="num">Lv 100</th></tr>`;
    const statTotSub =
      isFixedTm && tm
        ? `${tm.mg ? 'Mega Form · ' : ''}${esc(tm.nat)} Nature · ${evTot}&nbsp;EVs · IVs ${tm.iv.join('/')}`
        : isGift && tm
          ? `Lv ${tm.lv || 1} Gift · ${tm.perfectIvs ? '6×31 IV' : '0–31 IV'} · 0 EV · Random Nature (−/+10%)`
          : isStatic && tm
            ? `Lv ${tm.lv || '?'} encounter · 0–31 IV · 0 EV · Random Nature (−/+10%)`
            : `Min: 0 IV / 0 EV / −Nature · Max: 31 IV / 252 EV / +Nature`;
    const bstVal = tm && Array.isArray(tm.bs) ? tm.bs.reduce((a, b) => a + b, 0) : (p.st?.[6] ?? 0);
    const bstDelta = (p.st?.[6] ?? 0) - (p.ob ?? 0);
    const bstArrowHtml =
      '<span class="ui-ic icon-[lucide--arrow-right] inline-block align-[-0.12em] opacity-60 mx-0.5" aria-hidden="true"></span>';
    const bstStr =
      !tm && bstDelta !== 0
        ? `${p.ob}${bstArrowHtml}<b>${p.st?.[6] ?? 0}</b> <span style="color:${bstDelta > 0 ? '#15803d' : '#dc2626'}">(${bstDelta > 0 ? '+' : ''}${bstDelta})</span>`
        : `<b>${bstVal}</b>`;
    const siblings = DEX_BY_DEXNUM[p.d] || [];
    const forms: DexEntry[] = [rawP, ...siblings.filter((form) => form.i !== p.i)];
    const retypePill = formSlot(
      forms.map((form) =>
        form.r && form.ot
          ? `<span class="dex-retype-inline" title="Updated typing in Vol. II  -  originally ${form.ot.map((ti) => TYPES[ti]).join(' / ')}">✨ Was ${form.ot.map(tpill).join('')}</span>`
          : '',
      ),
    );

    // Biology / Training / Breeding Infobox (Always pinned on Modal Footer!)
    const bi = p.bi || ([0, 0, 0, 0, 70, 0, 127, 20, 0, 0, 'None', []] as NonNullable<GuideDexEntry['bi']>);
    const [ht, wt, cr, bx, fr, xg, gr, ec, eg1, eg2, evy, witems] = bi;
    const eggStr = eg1 === eg2 ? EGG_GROUPS[eg1] || ' - ' : `${EGG_GROUPS[eg1] || ' - '} / ${EGG_GROUPS[eg2] || ' - '}`;
    const wildItHtml =
      witems && witems.length > 0
        ? `<div class="bp-wild-list">${witems
            .map(([wnm, wpct, wik]) => {
              const ic = ITEM_ICONS[wik]
                ? `<img src="${ITEM_ICONS[wik]}" class="size-[15px] [image-rendering:pixelated] shrink-0">`
                : '';
              return `<span class="bp-wild-it clk-inline" role="button" tabindex="0" data-item-link="${esc(wik)}">${ic}<span>${esc(wnm)}</span> <span class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">(${wpct})</span></span>`;
            })
            .join('')}</div>${
            witems.length === 1
              ? '<div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">Wild encounter drop</div>'
              : ''
          }`
        : '<div class="bp-val bp-muted">None</div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">No wild drops</div>';
    const catchPct = cr > 0 ? Math.min(100, Math.round((cr / 765) * 1000) / 10) : 0;
    const infoboxHtml =
      `<div class="bp-infobox dex-bio-grid grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-px overflow-hidden">` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Biology</div><div class="bp-val">${(ht / 10).toFixed(1)} m · ${(wt / 10).toFixed(1)} kg</div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">Height · Weight</div></div>` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Catch Rate &amp; EXP</div><div class="bp-val" title="Catch Rate ${cr} (~${catchPct}% with a Poké Ball at full HP)">Rate ${cr} <span class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">(~${catchPct}% <span class="bp-ball-pre">Poké </span>Ball)</span></div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">EXP <b>${bx}</b> · Friendship <b>${fr}</b></div></div>` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Training &amp; Growth</div><div class="bp-val">EV: ${esc(evy)}</div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">${esc(EXP_GROUPS[xg] || 'Medium Fast')}</div></div>` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Gender Ratio</div>${formatGenderHtml(gr)}</div>` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Breeding</div><div class="bp-val">${esc(eggStr)}</div><div class="bp-sub text-[11px] text-slate-600 font-semibold leading-[1.3]">${ec} Cycles (~${(ec * 256).toLocaleString()} steps)</div></div>` +
      `<div class="bp-cell"><div class="bp-lbl text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis">Wild Held Items</div>${wildItHtml}</div>` +
      `</div>`;

    // Obtainability (clickable chips inside 📍 Find tab)
    let locHtml: string;
    const fmtLocChip = (raw: string): string => {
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
      const chip = (content: string) => {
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
    const lcList = p.lc || [];
    if (lcList.length > 0) {
      locHtml = `<div class="gm-chip-wrap">${lcList.map(fmtLocChip).join('')}</div>`;
    } else {
      const pars: DexEntry[] = [];
      for (const pi of EVO_PARENTS[p.i] || []) {
        const par = DEX_BY_I[pi];
        if (par) {
          pars.push(par);
        }
      }
      if (pars.length > 0) {
        locHtml = `<div class="text-[12px] text-slate-700 dark:text-zinc-300">Evolve from: ${pars.map((pr) => `<span class="clk-inline text-blue-700! dark:text-blue-400! font-extrabold!" role="button" tabindex="0" data-dex="${pr.i}">${esc(pr.n)}</span>`).join(' / ')}</div>`;
      } else {
        locHtml =
          '<div class="text-[11.5px] text-slate-600 dark:text-zinc-300">Special event, gift, or Mega form - see Evolution Chain &amp; Chapter Guide.</div>';
      }
    }

    // Notable Trainer Appearances (compact shortened chips inside 📍 Find tab)
    // A trainer fielding Mega Scizor still fields Scizor: fold Mega-form appearances into the base species' list
    const _bossByPidx = getBossByPidx();
    const _megaIds = new Set<number>();
    for (const e of EVO_EDGES[String(p.i)] || []) {
      if (e[3] && DEX_BY_I[e[0]]) {
        _megaIds.add(e[0]);
      }
    }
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
              const cleanTrn = sanitizeTrainerLabel(trn);
              const sNm = _shortTrName(cleanTrn);
              const sLoc = _shortTrLoc(loc);
              const locBit = sLoc
                ? ` <span class="gm-tr-chip-loc text-slate-500 text-[10.5px] font-semibold whitespace-nowrap overflow-hidden text-ellipsis min-w-0 max-w-[145px]">· ${esc(sLoc)}</span>`
                : '';
              const fullTip = `${cleanTrn} (Lv ${lv})${loc ? ` · ${loc}` : ''}  -  Open this loadout (Calc available)`;
              const megaBit = _megaTmks.has(tmk)
                ? ' <span class="gm-tr-chip-mega text-[9.5px] font-black tracking-[.04em] uppercase text-[#6d28d9] bg-[#ede9fe] [border:1px_solid_#ddd6fe] rounded-full py-0 px-1.5 leading-[15px] whitespace-nowrap shrink-0" title="Mega Evolves in battle">Mega</span>'
                : '';
              return `<span class="gm-mon-chip gm-tr-chip" role="button" tabindex="0" data-trmon="${esc(tmk)}" title="${esc(fullTip)}">${sImg}<b>${esc(sNm)}</b> <span class="gm-tr-chip-lv text-sky-700 whitespace-nowrap shrink-0">Lv&nbsp;${lv}</span>${megaBit}${locBit}</span>`;
            })
            .join('')}</div></div>`
        : '';

    // Active 4-move loadout (integrated seamlessly as first tab when opened from a trainer battle or Mystery Gift!)
    let actMoveRows = '';
    let tmLoadoutHtml = '';
    const hasActMvs = Boolean(tm && (tm.mvs || []).length > 0);
    if (tm) {
      const abKey = normalizeKey(tm.ab);
      const abRec = ABILITIES_DB[abKey];
      const itKey = tm.itKey || normalizeKey(tm.it);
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
        ? `<div class="dex-tm-chip dex-tm-ab-cell"${abRec?.[1] ? ` title="${esc(abRec[1])}"` : ''}><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-muted-foreground block mb-0 leading-[1.15]">${abLbl}</span><span class="clk-inline dex-tm-ab" role="button" tabindex="0" data-ab-link="${esc(abKey)}">${tm.isHa ? 'HA: ' : ''}${esc(tm.ab)}</span>${abDescHtml}</div>`
        : '';
      const itChip = `<div class="dex-tm-chip"${itRec?.[3] ? ` title="${esc(itRec[3])}"` : ''}><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-muted-foreground block mb-0 leading-[1.15]">Held Item</span>${
        tm.it
          ? `<span class="clk-inline dex-tm-it" role="button" tabindex="0" data-item-link="${esc(itKey)}">${itIc}${esc(tm.it)}</span>${itDescHtml}`
          : `<span class="text-muted-foreground font-bold">None</span>`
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
            ? `<span class="clk-inline font-extrabold!" role="button" tabindex="0" data-item-link="${esc(ballKey)}">${ballIc}${esc(tm.ball)}</span>`
            : `<b>${ballIc}${esc(tm.ball)}</b>`
          : `<b>${esc(otMainRaw)}</b>`;
        const giftGenderTxt = tm.gender === 0 || tm.gender === 1 ? formatGenderLabel(tm.gender) : '';
        const giftExtraRaw = [tm.ball ? otMainRaw : '', tm.perfectIvs ? '6×31 IV' : '', tm.isEgg ? 'Egg' : '']
          .filter(Boolean)
          .join(' · ');
        const distTip = [
          tm.ball,
          otMainRaw,
          giftGenderTxt,
          tm.sh ? 'Shiny' : '',
          tm.perfectIvs ? '6×31 IV' : '',
          tm.isEgg ? 'Mystery Egg' : '',
        ]
          .filter(Boolean)
          .join(' · ');
        const distChip = `<div class="dex-tm-chip" title="${esc(distTip)}"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-muted-foreground block mb-0 leading-[1.15]">Distribution</span><div class="dex-tm-dist-row whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${ballPart}${giftExtraRaw ? `<span class="dex-tm-dist-meta"> · ${esc(giftExtraRaw)}</span>` : ''}</div></div>`;
        const stCls = (tm.status && GIFT_STATUS_CLS[tm.status]) || ' is-upcoming';
        const stTxt = (tm.status && GIFT_STATUS_TXT[tm.status]) || 'Upcoming';
        const stPillHtml = `<span class="dex-tm-status${stCls}">${stTxt}${tm.dateTxt ? ` · ${esc(tm.dateTxt)}` : ''}</span>`;
        const noteHtml = tm.text
          ? `<div class="dex-tm-note bg-[var(--surface-elevated)] border-t border-border py-[3px] px-4.5 text-[10.5px] leading-[1.3] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis" title="${esc(tm.text)}">${esc(tm.text)}</div>`
          : '';
        tmLoadoutHtml = `<div class="dex-tm-box is-gift"><div class="dex-tm-bar flex items-center justify-between gap-2 py-1.5 px-4.5 bg-[var(--surface-elevated)] border-b border-border min-w-0"><span class="dex-tm-bar-ttl font-mono text-[9.5px] font-bold uppercase tracking-[.09em] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(tm.title || 'Mystery Gift')}</span>${stPillHtml}</div><div class="dex-tm-loadout">${abChip}${itChip}${distChip}</div>${noteHtml}</div>`;
      } else if (isStatic) {
        const whereChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-muted-foreground block mb-0 leading-[1.15]">Location</span><b>${esc(tm.md || tm.tr || 'Unknown')}</b><div class="dex-tm-desc">Lv&nbsp;${tm.lv || '?'} · Level-up moves at encounter</div></div>`;
        const noteHtml = tm.hint
          ? `<div class="dex-tm-note border-t border-border px-4.5 py-2 text-xs leading-5 whitespace-normal text-foreground"><strong>How to encounter</strong> · ${esc(tm.hint)}</div>`
          : '';
        tmLoadoutHtml = `<div class="dex-tm-box is-static"><div class="dex-tm-bar flex items-center justify-between gap-2 py-1.5 px-4.5 bg-[var(--surface-elevated)] border-b border-border min-w-0"><span class="dex-tm-bar-ttl font-mono text-[9.5px] font-bold uppercase tracking-[.09em] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(tm.title || tm.cat || 'Static Encounter')}</span></div><div class="dex-tm-loadout">${abChip}${itChip}${whereChip}</div>${noteHtml}</div>`;
      } else if (tm.kind === 'trade') {
        const natHint = formatNatureHint(tm.nat, tm.pi, tm.mi);
        const natMod = natHint.boost && natHint.drop ? ` · +${natHint.boost} −${natHint.drop}` : '';
        const natChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-muted-foreground block mb-0 leading-[1.15]">Nature &amp; IVs</span><b>${esc(tm.nat || 'Hardy')}</b><div class="dex-tm-desc">IVs ${esc((tm.iv || []).join('/'))}${natMod} · Lv&nbsp;${tm.lv || '?'}</div></div>`;
        const whereTarget = resolveWhereMapTarget(tm.tr || '');
        const whereLabel = esc(tm.tr || 'In-Game Trade');
        const whereBody = whereTarget
          ? `<button type="button" class="where-map-link font-bold text-left" data-where-map="${whereMapAttr(whereTarget)}" title="Open map for ${whereLabel}">${whereLabel}</button>`
          : `<b>${whereLabel}</b>`;
        const whereChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-muted-foreground block mb-0 leading-[1.15]">Trade Location</span>${whereBody}<div class="dex-tm-desc">Fixed nature, ability, held item &amp; IV spread</div></div>`;
        tmLoadoutHtml = `<div class="dex-tm-box is-trade"><div class="dex-tm-bar flex items-center justify-between gap-2 py-1.5 px-4.5 bg-[var(--surface-elevated)] border-b border-border min-w-0"><span class="dex-tm-bar-ttl font-mono text-[9.5px] font-bold uppercase tracking-[.09em] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(tm.title || 'In-Game Trade')} · Loadout</span></div><div class="dex-tm-loadout">${abChip}${itChip}${natChip}${whereChip}</div></div>`;
      } else if (tm.kind === 'party') {
        const tmGender = tm.gender ?? tm.g;
        const gText = tmGender === 2 ? 'Genderless · ' : '';
        const stLabels: Readonly<Record<number, string>> = {
          1: 'PAR',
          2: 'SLP',
          3: 'FRZ',
          4: 'BRN',
          5: 'PSN',
          6: 'TOX',
        };
        const stBadge = tm.battleStatus ? stLabels[tm.battleStatus] || '' : '';
        const hpTxt =
          tm.maxHp && tm.maxHp > 0 ? `HP ${tm.hp ?? tm.maxHp}/${tm.maxHp}${stBadge ? ` · ${stBadge}` : ''}` : stBadge;
        const stageNames = ['Atk', 'Def', 'SpA', 'SpD', 'Spe', 'Acc', 'Eva'];
        const stageTxt = Array.isArray(tm.stages)
          ? tm.stages
              .map((v, idx) => (v ? `${v > 0 ? '+' : ''}${v} ${stageNames[idx]}` : ''))
              .filter(Boolean)
              .join(' ')
          : '';
        const natChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-muted-foreground block mb-0 leading-[1.15]">Nature &amp; Training</span><b>${esc(tm.nat)}</b><div class="dex-tm-desc">${gText}${tm.sh ? 'Shiny · ' : ''}${evTot}&nbsp;EVs · Lv&nbsp;${tm.lv}${hpTxt ? ` · ${esc(hpTxt)}` : ''}${stageTxt ? ` · ${esc(stageTxt)}` : ''}</div></div>`;
        const calcBtn =
          tm.partyIdx === null || tm.partyIdx === undefined
            ? ''
            : `<span class="dex-tm-bar-acts"><button type="button" class="gm-walk-btn is-sm is-sec" onclick="event.stopPropagation();closeGuideModal();calcLoadPartySlot(${Number(tm.partyIdx)})" title="Load this Pokémon into the Damage Calculator"><svg class="ui-ic" aria-hidden="true"><use href="#ic-swords"/></svg><span>Load in Calc</span></button></span>`;
        tmLoadoutHtml = `<div class="dex-tm-box"><div class="dex-tm-bar flex items-center justify-between gap-2 py-1.5 px-4.5 bg-[var(--surface-elevated)] border-b border-border min-w-0"><span class="dex-tm-bar-ttl font-mono text-[9.5px] font-bold uppercase tracking-[.09em] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(sanitizeTrainerLabel(tm.tr || 'Team Party'))} · Loadout</span>${calcBtn}</div><div class="dex-tm-loadout">${abChip}${itChip}${natChip}</div></div>`;
      } else {
        const tmGender = tm.gender ?? tm.g;
        const gText = tmGender === 2 ? 'Genderless · ' : '';
        const stLabels: Readonly<Record<number, string>> = {
          1: 'PAR',
          2: 'SLP',
          3: 'FRZ',
          4: 'BRN',
          5: 'PSN',
          6: 'TOX',
        };
        const stBadge = tm.battleStatus ? stLabels[tm.battleStatus] || '' : '';
        const hpTxt =
          tm.maxHp && tm.maxHp > 0 ? `HP ${tm.hp ?? tm.maxHp}/${tm.maxHp}${stBadge ? ` · ${stBadge}` : ''}` : stBadge;
        const stageNames = ['Atk', 'Def', 'SpA', 'SpD', 'Spe', 'Acc', 'Eva'];
        const stageTxt = Array.isArray(tm.stages)
          ? tm.stages
              .map((v, idx) => (v ? `${v > 0 ? '+' : ''}${v} ${stageNames[idx]}` : ''))
              .filter(Boolean)
              .join(' ')
          : '';
        const natChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-muted-foreground block mb-0 leading-[1.15]">Nature &amp; Training</span><b>${esc(tm.nat)}</b><div class="dex-tm-desc">${gText}${tm.sh ? 'Shiny · ' : ''}${tm.mg ? 'Mega Evolves · ' : ''}${evTot}&nbsp;EVs · Lv&nbsp;${tm.lv}${hpTxt ? ` · ${esc(hpTxt)}` : ''}${stageTxt ? ` · ${esc(stageTxt)}` : ''}</div></div>`;
        const trRec = tm.tid === null || tm.tid === undefined ? null : getTrainers()[String(tm.tid)];
        const trWalkBtn =
          trRec && trRec.a
            ? `<button type="button" class="gm-walk-btn is-sm" onclick="event.stopPropagation();jumpToTrainerInGuide('${esc(trRec.a)}', ${trRec.a.startsWith('zone-') || trRec.a.startsWith('boss-') || trRec.a.startsWith('ch-') ? 'true' : 'false'})" title="Jump to this trainer in the Walkthrough"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Walkthrough</span></button>`
            : '';
        const tmk =
          tm._tmk ||
          (tm.tid !== null && tm.tid !== undefined && tm._slot !== '' && tm._slot !== undefined
            ? `${tm.tid}:${tm._slot}`
            : '');
        const trCalcBtn = tmk
          ? `<button type="button" class="gm-walk-btn is-sm is-sec" onclick="event.stopPropagation();closeGuideModal();calcLoadTrainerMon('${esc(tmk)}')" title="Load ${esc(tm.n || 'this Pokémon')} into the Damage Calculator"><svg class="ui-ic" aria-hidden="true"><use href="#ic-swords"/></svg><span>Calc</span></button>`
          : '';
        const fullTeamBtn =
          tm.tid !== null && tm.tid !== undefined && trRec
            ? `<button type="button" class="gm-walk-btn is-sm is-sec" data-trainer-link="${tm.tid}" data-card-mode="${esc(tm.cardMode)}" data-tr-hi="${esc(`${tm.tid}:${tm._slot ?? ''}`)}" title="Open trainer dossier &amp; full team"><svg class="ui-ic" aria-hidden="true"><use href="#ic-user"/></svg><span>Full Team</span></button>`
            : '';
        tmLoadoutHtml = `<div class="dex-tm-box"><div class="dex-tm-bar flex items-center justify-between gap-2 py-1.5 px-4.5 bg-[var(--surface-elevated)] border-b border-border min-w-0"><span class="dex-tm-bar-ttl font-mono text-[9.5px] font-bold uppercase tracking-[.09em] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(sanitizeTrainerLabel(tm.tr))} · Loadout</span><span class="dex-tm-bar-acts">${trWalkBtn}${trCalcBtn}${fullTeamBtn}</span></div><div class="dex-tm-loadout">${abChip}${itChip}${natChip}</div></div>`;
      }

      actMoveRows = (tm.mvs || [])
        .map((mid, mvIdx) => {
          const mv = MOVES[mid];
          if (!mv) {
            return '';
          }
          const bp = mv[3] > 1 ? mv[3] : mv[3] === 1 ? 'Var' : ' - ';
          const acc = mv[4] >= 1 && mv[4] <= 100 ? `${mv[4]}%` : ' - ';
          const isStab = mv[2] !== 0 && p.t.includes(mv[1]);
          const stabTag = isStab ? ' <span class="mcb-stab" title="1.5× Same-Type Attack Bonus">STAB</span>' : '';
          const livePpVal = Array.isArray(tm.livePp) && tm.livePp[mvIdx] !== undefined ? tm.livePp[mvIdx] : null;
          const liveMaxVal =
            Array.isArray(tm.liveMaxPp) && tm.liveMaxPp[mvIdx] !== undefined && tm.liveMaxPp[mvIdx] > 0
              ? tm.liveMaxPp[mvIdx]
              : mv[5];
          const ppCell = livePpVal !== null && liveMaxVal ? `${livePpVal}/${liveMaxVal}` : mv[5] || ' - ';
          return (
            `<tr class="clk-row" role="button" tabindex="0" data-move-link="${mid}">` +
            `<td><b>${esc(mv[0])}</b>${stabTag}<div class="dex-mv-desc [display:-webkit-box] [-webkit-box-orient:vertical] [-webkit-box-line-clamp:2] [-webkit-line-clamp:2] [line-clamp:2] overflow-hidden text-[10.5px] text-slate-600 leading-[1.35] mt-[3px] font-medium min-h-[calc(1.35em_*_2)] max-h-[calc(1.35em_*_2)]">${mv[6] ? esc(mv[6]) : ''}</div></td>` +
            `<td>${tpill(mv[1])}</td><td>${catImg(mv[2])}</td><td><b>${bp}</b></td><td>${acc}</td><td>${ppCell}</td></tr>`
          );
        })
        .join('');
    }

    const _fmtMoveRow = (
      srcHtml: string,
      mid: number | string,
      isNew: number | boolean | undefined,
      srcTdCls?: string,
    ): string => {
      const mv = MOVES[Number(mid)];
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
      const tdAttr = srcTdCls ? ` class="${srcTdCls}"` : '';
      return `<tr class="clk-row ${isNew ? 'ls-new' : ''}" role="button" tabindex="0" data-move-link="${mid}"><td${tdAttr}>${srcHtml}</td><td><b>${esc(mv[0])}</b>${stabTag}${tag}</td><td>${tpill(mv[1])}</td><td>${catImg(mv[2])}</td><td>${bp}</td><td>${acc}</td><td>${pp}</td></tr>`;
    };
    const lsList = p.ls || [];
    const lsRows = () =>
      lsList
        .map((x) => {
          const lvNum = x[0] ?? 0;
          let lv = `Lv&nbsp;${lvNum}`;
          if (lvNum === 0) {
            lv = 'Evo';
          } else if (lvNum === 1) {
            lv = 'Lv&nbsp;1';
          }
          return _fmtMoveRow(`<b>${lv}</b>`, x[1] ?? 0, x[2]);
        })
        .join('');
    const tmEntries = [
      ...(p.tm || []).map((b) => TM_STD[b]).filter((v): v is NonNullable<typeof v> => Boolean(v)),
      ...(p.xt || []).map((b) => TM_EXT[Number(b)]).filter((v): v is NonNullable<typeof v> => Boolean(v)),
    ];
    const mvCols = window.innerWidth <= 720 ? 6 : 7;
    const tmRows = () =>
      tmEntries.length > 0
        ? tmEntries
            .map((tmRow) =>
              _fmtMoveRow(
                `<span class="dex-tm-code [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace] text-[10.5px] font-black text-blue-700 whitespace-nowrap">${esc(tmRow[0])}</span>`,
                tmRow[3] || 0,
                0,
              ),
            )
            .join('')
        : `<tr><td colspan="${mvCols}" class="dex-mv-empty">No compatible TMs recorded for this form.</td></tr>`;
    const eggList = p.eg || [];
    const eggRows = () =>
      eggList.length > 0
        ? eggList.map((m) => _fmtMoveRow('<span class="dex-egg-src">Egg</span>', m, 0, 'ls-egg-src')).join('')
        : `<tr><td colspan="${mvCols}" class="dex-mv-empty">No Egg / DexNav moves recorded for this form.</td></tr>`;

    // ROM-extracted Move Tutors (60 Shard + 9 Special)
    const tutorsDb = getTutorsSync();
    const tutorById = tutorsDb ? new Map(tutorsDb.tutors.map((tr) => [tr.id, tr])) : null;
    const monTutorIds = tutorsDb?.byMon?.[String(p.i)] || [];
    const tutorRows = () =>
      monTutorIds.length > 0
        ? monTutorIds
            .map((mid) => {
              const tr = tutorById ? tutorById.get(mid) : null;
              let badge =
                '<span class="dex-tm-code [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace] text-[10.5px] font-black text-blue-700 whitespace-nowrap">Tutor</span>';
              if (tr) {
                if (tr.cost > 0) {
                  const colorFull = `${tr.color.charAt(0).toUpperCase()}${tr.color.slice(1)}`;
                  badge = `<span class="tutor-shard-pill is-${esc(tr.color)}" title="${esc(colorFull)} Shard ×${tr.cost}">${esc(colorFull.charAt(0))}·${tr.cost}</span>`;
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
    const wildHeldList = whDb?.byPidx?.[String(p.i)] || [];
    const wildHeldHtml =
      wildHeldList.length > 0
        ? `<div class="dex-find-sec flex flex-col gap-1.5"><div class="bp-sec-hdr text-[12px] font-black text-slate-900 [margin:12px_0_5px] flex items-center justify-between gap-1.5 flex-wrap"><span>Wild Held Items (${wildHeldList.length})</span><span class="text-[10px] text-slate-600 dark:text-zinc-300">Compound Eyes boosts 50%${bstArrowHtml}60%, 5%${bstArrowHtml}20%</span></div>` +
          `<div class="gm-chip-wrap">${wildHeldList
            .map(([, inm, ik, pct]) => {
              const ce = COMPOUND_EYES_PCT[pct] || '100%';
              const ic = ITEM_ICONS[ik]
                ? `<img src="${ITEM_ICONS[ik]}" width="18" height="18" class="[image-rendering:pixelated]" alt="">`
                : '';
              return `<span class="gm-mon-chip clk-inline" role="button" tabindex="0" data-item-link="${esc(ik)}" title="Wild drop rate: ${pct}% (With Compound Eyes: ${ce})  -  Click for item details">${ic}<b>${esc(inm)}</b> <span class="wh-pct">${pct}%</span></span>`;
            })
            .join('')}</div></div>`
        : '';
    const wildHeldMini =
      wildHeldList.length > 0
        ? ` · Wild Held: ${wildHeldList
            .map(
              ([, inm, ik, pct]) =>
                `<span class="clk-inline wh-mini-chip" role="button" tabindex="0" data-item-link="${esc(ik)}" title="Wild drop rate: ${pct}%">${esc(inm)} (${pct}%)</span>`,
            )
            .join(', ')}`
        : '';

    const normUri = MON_IMG[p.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
    const shinyUri = getShinyImg(p.s) || normUri;
    const initUri = initShiny ? shinyUri : normUri;
    const flavor = renderDexFlavor;
    const abLinks = (() => {
      const out: string[] = [];
      for (let idx = 0; idx < (p.ab || []).length; idx++) {
        const a = p.ab[idx];
        if (!a || a === '--' || (idx === 1 && a === p.ab[0])) {
          continue;
        }
        const ak = normalizeKey(a);
        const isHa = (!p.m && idx === 2) || (!p.m && p.ab[2] === a && a !== p.ab[0] && a !== p.ab[1]);
        out.push(
          `<span class="clk-inline font-extrabold ${isHa ? 'text-violet-700 dark:text-violet-300' : 'text-slate-900 dark:text-zinc-100'}" role="button" tabindex="0" data-ab-link="${esc(ak)}">${isHa ? 'HA: ' : ''}${esc(a)}</span>`,
        );
      }
      return out.join(' · ');
    })();
    const msLink =
      p.m && p.ms
        ? ` · <span class="whitespace-nowrap">Hold <span class="clk-inline text-amber-700 dark:text-amber-300! font-extrabold!" role="button" tabindex="0" data-item-link="${esc(normalizeKey(p.ms))}">${esc(p.ms)}</span></span>`
        : '';
    const hasPreEvo = (EVO_PARENTS[p.i] || []).length > 0 && !p.m;
    const hasEvo = _hasEvoFamily(p.i);
    const hasForms = siblings.length > 1;
    const findCount = lcList.length + trApps.length;

    const availTabs: string[] = [];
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
    const footByTab: Record<string, string> = {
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

    const tabBtn = (key: string, label: string, countHtml: string, tip: string) => {
      const on = key === effTab;
      const reAttr = key === 'ls' && hasPreEvo ? ' data-foot-relearn="1"' : '';
      return `<button type="button" class="dex-mv-tab${on ? ' active' : ''}" role="tab" aria-selected="${on ? 'true' : 'false'}" data-mv-tab="${key}" data-foot-txt="${esc(footByTab[key] || '')}"${reAttr} title="${esc(tip)}" onclick="switchDexMvTab(this,'${key}')">${label}${countHtml}</button>`;
    };
    const tabsHtml =
      (hasActMvs && tm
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
      tabBtn('ls', '📖 Level-Up', ` <span>${lsList.length}</span>`, 'Level-Up Learnset') +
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
          const baseNm0 = siblings[0]?.n || '';
          const cards = siblings
            .map((sf) => {
              const fUri =
                MON_IMG[sf.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
              const isCur = sf.i === p.i;
              const fShort = _shortDexFormLabel(sf.n, baseNm0);
              return (
                `<div class="dex-form-card${isCur ? ' cur' : ''}" title="${esc(sf.n)} · BST ${sf.st?.[6] ?? ''}" ${isCur ? '' : `role="button" tabindex="0" data-dex="${sf.i}"`}>` +
                `<img class="df-spr" src="${fUri}" alt="${esc(sf.n)}">` +
                `<div class="dex-form-card-info min-w-0 flex-1 flex flex-col gap-0.5">` +
                `<div class="dex-form-card-nm">${esc(fShort)}</div>` +
                `<div class="dex-form-card-sub flex items-center gap-[3px] flex-nowrap">${sf.t.map(tpill).join('')}<span class="dex-form-card-bst">${sf.st?.[6] ?? ''}</span></div>` +
                `</div></div>`
              );
            })
            .join('');
          return `<div class="dex-mv-pane dex-forms-pane${effTab === 'forms' ? ' active' : ''}" data-mv-pane="forms" data-form-dex="${p.d}"><div class="dex-forms-grid grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[7px] [align-content:start]">${cards}</div></div>`;
        })()
      : '';
    const findPaneHtml =
      `<div class="dex-mv-pane dex-find-pane${effTab === 'find' ? ' active' : ''}" data-mv-pane="find">` +
      `<div class="dex-find-sec flex flex-col gap-1.5"><div class="bp-sec-hdr text-[12px] font-black text-slate-900 [margin:12px_0_5px] flex items-center justify-between gap-1.5 flex-wrap"><span>📍 Where to Find (Wild, Grotto, Gift &amp; Static)${lcList.length > 0 ? ` (${lcList.length})` : ''}</span></div>${locHtml}</div>` +
      `${wildHeldHtml}${trAppHtml}</div>`;

    const dexEdArt = resolveDexEditorialArt(p);
    const dexEdArtBtnHtml = buildDexEditorialArtToggleHtml(dexEdArt);
    const dexShinyBtnHtml = `<button type="button" class="dex-view-btn dex-shiny-btn${initShiny ? ' is-active' : ''}" data-dex-shiny-toggle="1" onclick="toggleDexModalShiny(this)" aria-pressed="${initShiny ? 'true' : 'false'}" title="Toggle Shiny / Normal sprite"><span id="dex-hero-spr-lbl">${initShiny ? '✨ Shiny' : 'Shiny'}</span></button>`;
    const dexHeroActsHtml = `<div class="dex-hero-acts inline-flex items-center gap-1.5 shrink-0 ml-auto">${dexShinyBtnHtml}${dexEdArtBtnHtml}</div>`;

    const heroGenderVal = tm ? (tm.gender ?? tm.g) : undefined;
    const heroGenderPin =
      heroGenderVal === 0 || heroGenderVal === 1
        ? formatGenderBadgeHtml(heroGenderVal, 'absolute bottom-[3px] right-[4px] text-[10px]! pointer-events-none z-1')
        : '';

    const bodyHtml = `<div class="dex-sheet">
    <div class="dex-entry-bar [grid-column:1_/_-1] relative grid grid-cols-[auto_1fr] gap-3 items-center shrink-0">
      <button type="button" class="dex-spr-box dex-spr-toggle relative${initShiny ? ' shiny-box' : ''}" id="dex-hero-spr-btn" data-mon-name="${esc(p.n)}" data-mon-key="${esc(p.s || '')}" data-shiny="${initShiny ? '1' : '0'}" data-ed-art-active="0" onclick="toggleDexModalShiny(this)" title="Click to toggle Shiny / Normal sprite" aria-pressed="${initShiny ? 'true' : 'false'}">
        <div class="dex-spr-stage w-full h-full flex items-center justify-center overflow-hidden shrink-0"><img id="dex-hero-spr-img" class="ed-pixel-sprite" fetchpriority="high" src="${initUri}" decoding="sync" alt="${esc(p.n)}${initShiny ? ' Shiny' : ''}"><canvas id="dex-hero-spr-cvs" class="dex-spr-cvs" hidden></canvas></div>${heroGenderPin}
      </button>
      <div class="dex-entry-main min-w-0 flex flex-col gap-1">
        <div class="dex-hero-meta flex items-center justify-between gap-2 flex-wrap">
          <div class="dex-hero-lead"><div class="dex-hero-types inline-flex items-center gap-1 shrink-0">${p.t.map(tpill).join('')}</div><div class="dex-hero-abs">${abLinks}${msLink}${wildHeldMini}</div></div>
          ${dexHeroActsHtml}
        </div>
        <div class="dex-flavor-block">${formSlot(forms.map(flavor), 'flex flex-col gap-0.5')}</div>
      </div>
    </div>
    ${tm ? tmLoadoutHtml : ''}
    <div class="dex-cols grid grid-cols-[minmax(0,_0.94fr)_minmax(0,_1.18fr)] gap-0 items-stretch flex-none min-h-[372px]">
      <div class="dex-col-l">
        <div class="bp-sec-hdr shrink-0 flex items-center justify-between gap-1.5 flex-wrap"><span>📊 ${isFixedTm && tm ? `Stats at Lv&nbsp;${tm.lv}${tm.lvDelta ? ` (${tm.lvDelta > 0 ? `+${tm.lvDelta} Challenge` : `${tm.lvDelta} Easy`})` : ''} &amp; Base Spread` : isGift && tm ? `Stats at Lv&nbsp;${tm.lv || 1} (Mystery Gift) &amp; Base Spread` : isStatic && tm ? `Stats at Lv&nbsp;${tm.lv || '?'} (Encounter) &amp; Base Spread` : 'Base Stats &amp; Ranges'}</span><span class="text-[11px] text-muted-foreground">BST ${bstStr}</span></div>
        <div class="tbl-scroll bp-stat-box shrink-0 overflow-visible">
        <table class="bp-stat-tbl w-full border-separate [border-spacing:0] text-[11px]">
          <thead>${statThead}</thead>
          <tbody>${statRows}<tr class="tot-row"><td>Total</td><td class="num">${bstVal}</td><td colspan="3" class="text-[10px] text-slate-500 font-semibold">${statTotSub}</td></tr></tbody>
        </table>
        </div>
        <div class="bp-sec-hdr shrink-0 flex items-center justify-between gap-1.5 flex-wrap"><span>🛡 Type Effectiveness (Defensive)</span>${retypePill}</div>
        ${renderTypeDefTable(forms)}
      </div>
      <div class="dex-col-r">
        <div class="dex-col-r-inner">
          <div class="dex-mv-bar flex items-center justify-between gap-0 flex-nowrap min-w-0 shrink-0">
            <div class="dex-mv-tabs sc-mask-x" role="tablist" aria-label="Pokémon Details Tabs">${tabsHtml}</div>
          </div>
          <div class="dex-r-frame flex-[1_1_0] min-h-0 flex flex-col overflow-hidden">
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
            <div class="dex-r-foot dex-ls-tip${isRelearnActive ? ' is-relearn' : ''}">${esc(footByTab[effTab] || '')}</div>
          </div>
        </div>
      </div>
    </div>
  </div>`;
    const anchor = tm?.kind === 'static' ? staticGuideAnchor(lcList, tm.lv, tm.md, getIdMapSync()) : '';
    const sheetResult: DexSheetResult = {
      body: bodyHtml,
      foot: infoboxHtml,
      activeTab: effTab,
      renderRows: { ls: lsRows, tm: tmRows, tutor: tutorRows, egg: eggRows },
    };
    if (anchor) {
      sheetResult.encounterAnchor = anchor;
    }
    return sheetResult;
  }

  // Bind deferred rows to the sheet that owns them. Back navigation and form
  // switches replace the sheet, so an old renderer can never fill a new one.
  const deferredRows = new WeakMap<Element, () => string>();
  function switchDexMvTab(btn: HTMLElement | null | undefined, tab: string): void {
    const colR = btn?.closest('.dex-col-r');
    if (!colR || !btn) {
      return;
    }
    revealDexTab(btn);
    mstate.dexActiveTab = tab;
    colR.querySelectorAll('.dex-mv-tab').forEach((b) => {
      const on = b === btn;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    colR.querySelectorAll<HTMLElement>('.dex-mv-pane').forEach((p) => {
      const renderer = deferredRows.get(p);
      if (p.dataset['mvPane'] === tab && renderer) {
        const tbody = p.tagName === 'TABLE' ? (p as HTMLTableElement).tBodies[0] : null;
        if (tbody) {
          tbody.innerHTML = replaceUiEmojis(renderer());
        }
        deferredRows.delete(p);
      }
      p.classList.toggle('active', p.dataset['mvPane'] === tab);
    });
    const headBar = colR.querySelector<HTMLElement>('.ls-head-bar');
    if (headBar) {
      const isTbl = tab === 'act' || tab === 'ls' || tab === 'tm' || tab === 'tutor' || tab === 'egg';
      headBar.hidden = !isTbl;
      headBar.querySelectorAll<HTMLElement>('[data-mv-head]').forEach((h) => {
        h.classList.toggle('active', h.dataset['mvHead'] === tab);
      });
    }
    const foot = colR.querySelector('.dex-r-foot');
    if (foot) {
      foot.innerHTML = replaceUiEmojis(esc(btn.dataset['footTxt'] || ''));
      foot.classList.toggle('is-relearn', btn.dataset['footRelearn'] === '1');
    }
    const lsEl = colR.querySelector<HTMLElement>('.dex-ls-wrap');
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

  function balanceDexSheetCols(): void {
    const sheet = document.querySelector('#gm-body .dex-sheet');
    if (!sheet) {
      return;
    }
    const colR = sheet.querySelector('.dex-col-r');
    const lsEl = colR?.querySelector<HTMLElement>('.dex-ls-wrap');
    if (lsEl) {
      // Sync every move table's empty-state colspan with the exact visible column count (6 on mobile when PP is hidden, 7 on desktop)
      const headBar = colR?.querySelector('.ls-head-bar');
      const _visCols = (tbl: HTMLTableElement | null | undefined): number => {
        const paneKey = tbl?.dataset['mvPane'];
        const headTbl =
          headBar && paneKey ? headBar.querySelector<HTMLTableElement>(`[data-mv-head="${paneKey}"]`) : null;
        const row = headTbl?.tHead?.rows[0] || tbl?.tHead?.rows[0];
        if (!row) {
          return paneKey === 'act' ? (window.innerWidth <= 720 ? 5 : 6) : window.innerWidth <= 720 ? 6 : 7;
        }
        const vis = [...row.cells].filter((c) => getComputedStyle(c).display !== 'none').length;
        return vis || row.cells.length || 7;
      };
      lsEl.querySelectorAll<HTMLTableElement>('table.dex-mv-pane').forEach((tbl) => {
        const emptyCell = tbl.querySelector<HTMLTableCellElement>('td.dex-mv-empty');
        if (emptyCell) {
          emptyCell.colSpan = _visCols(tbl);
        }
      });
      // Pad any short active move table with empty row slots so the table fills 100% of the fixed right-column height
      const wrapH = lsEl.clientHeight || 0;
      if (wrapH > 80) {
        const actTbl = lsEl.querySelector<HTMLTableElement>('table.dex-mv-pane.active');
        if (actTbl) {
          const tb = actTbl.tBodies?.[0];
          if (tb) {
            tb.querySelectorAll('tr.ls-pad-row').forEach((r) => r.remove());
            const realRows = [...tb.rows];
            const hasEmptyMsg = realRows.length === 1 && Boolean(realRows[0]?.querySelector('.dex-mv-empty'));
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
      ctx.modalShell.updateOneScrollEdge(lsEl);
    }
    ctx.modalShell.syncScrollEdgeFades(sheet);
  }

  let _dexAnimToken = 0;
  let _dexRomAnimTimer = 0;
  let _dexRomAnimState: RomAnimState | null = null;

  function _stopDexRomAnim(): void {
    if (_dexRomAnimTimer) {
      clearTimeout(_dexRomAnimTimer);
      _dexRomAnimTimer = 0;
    }
    _dexRomAnimState = null;
  }

  function _drawRomAnimFrame(st: RomAnimState): void {
    if (!st?.cvs?.isConnected) {
      _stopDexRomAnim();
      return;
    }
    const { anim, ctx, imgData, isShiny, seqIdx } = st;
    const step = anim?.seq?.[seqIdx];
    if (!step || !ctx || !imgData) {
      return;
    }
    const fi = step[0];
    const frame = anim.frames?.[fi];
    if (!frame) {
      return;
    }
    const pal = isShiny ? anim.palS : anim.palN;
    const out = imgData.data;
    const nBytes = frame.length;
    for (let i = 0, p = 0; i < nBytes; i++) {
      const bv = frame[i] ?? 0;
      const c0 = bv & 0xf;
      if (c0) {
        const q = c0 * 3;
        out[p] = pal[q] ?? 0;
        out[p + 1] = pal[q + 1] ?? 0;
        out[p + 2] = pal[q + 2] ?? 0;
        out[p + 3] = 255;
      } else {
        out[p + 3] = 0;
      }
      p += 4;
      const c1 = bv >> 4;
      if (c1) {
        const q = c1 * 3;
        out[p] = pal[q] ?? 0;
        out[p + 1] = pal[q + 1] ?? 0;
        out[p + 2] = pal[q + 2] ?? 0;
        out[p + 3] = 255;
      } else {
        out[p + 3] = 0;
      }
      p += 4;
    }
    ctx.putImageData(imgData, 0, 0);
  }

  function _startDexRomAnim(
    cvs: HTMLCanvasElement,
    img: HTMLImageElement | null,
    monKey: string,
    anim: RomAnimData,
    isShiny: boolean,
  ): void {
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
    const st: RomAnimState = { monKey, anim, cvs, ctx, imgData, isShiny, seqIdx: 0 };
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
      const dur = anim.seq[st.seqIdx]?.[1] || 100;
      st.seqIdx = (st.seqIdx + 1) % anim.seq.length;
      _dexRomAnimTimer = window.setTimeout(step, dur);
    };
    step();
  }

  function _applyDexHeroSprite(btn: HTMLElement | null | undefined, isShiny: boolean): void {
    if (!btn) {
      return;
    }
    const entryBar = btn.closest('.dex-entry-bar');
    const img = btn.querySelector<HTMLImageElement>('#dex-hero-spr-img');
    const cvs = btn.querySelector<HTMLCanvasElement>('#dex-hero-spr-cvs');
    const lbl = entryBar?.querySelector('#dex-hero-spr-lbl') ?? btn.querySelector('#dex-hero-spr-lbl');
    const shinyToggle = entryBar?.querySelector<HTMLElement>('[data-dex-shiny-toggle]');
    const monName = btn.dataset['monName'] || '';
    const monKey = btn.dataset['monKey'] || '';
    btn.dataset['shiny'] = isShiny ? '1' : '0';
    btn.setAttribute('aria-pressed', isShiny ? 'true' : 'false');
    btn.classList.toggle('shiny-box', isShiny);
    if (shinyToggle) {
      shinyToggle.classList.toggle('is-active', isShiny);
      shinyToggle.setAttribute('aria-pressed', isShiny ? 'true' : 'false');
    }
    if (lbl) {
      lbl.innerHTML = isShiny ? replaceUiEmojis('✨ Shiny') : 'Shiny';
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
      if (img.getAttribute('src') !== fallbackUri) {
        img.src = fallbackUri;
      }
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
    // Priority 1: 100% genuine in-game Boundless Black 2 Vol. II B2ST pixel-art animation from ROM!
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
  function toggleDexModalShiny(btn: HTMLElement | null | undefined): void {
    if (!btn) {
      return;
    }
    const entryBar = btn.closest('.dex-entry-bar');
    const fromShinyToggle = btn.dataset['dexShinyToggle'] === '1';
    const sprBtn = fromShinyToggle ? entryBar?.querySelector<HTMLElement>('#dex-hero-spr-btn') : btn;
    if (!sprBtn) {
      return;
    }
    if (sprBtn.dataset['edArtActive'] === '1') {
      sprBtn.dataset['edArtActive'] = '0';
      const img = sprBtn.querySelector<HTMLImageElement>('#dex-hero-spr-img');
      if (img) {
        img.classList.add('ed-pixel-sprite');
        img.classList.remove('ed-sugimori-art', 'w-full', 'h-full', 'object-contain');
      }
      const artBtn = entryBar?.querySelector<HTMLElement>('[data-ed-art-toggle]');
      if (artBtn) {
        artBtn.classList.remove('is-active');
        artBtn.setAttribute('aria-pressed', 'false');
        const lblSpan = artBtn.querySelector('span');
        if (lblSpan) {
          lblSpan.textContent = 'Artwork';
        }
      }
      _applyDexHeroSprite(sprBtn, fromShinyToggle ? true : sprBtn.dataset['shiny'] === '1');
      return;
    }
    const nextShiny = sprBtn.dataset['shiny'] !== '1';
    _applyDexHeroSprite(sprBtn, nextShiny);
  }

  function openStaticEncounterModal(pidx: number, opts?: StaticEncounterOpts, restoreScroll?: number): void {
    if (!coreReady || !dexReady || (!getIdMapSync() && !opts?.anchorsTried)) {
      ctx.modalShell.prepareModal(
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
    const mvs = movesAtLevel(p.ls || [], lv || 1);
    const payload: ScaledTrainerMon = {
      kind,
      tr: zone || title,
      title,
      md: zone || title,
      f: '',
      tid: 0,
      i: p.i,
      lv: lv || 1,
      mvs,
      bs: (p.st || []).slice(0, 6),
      st: [],
      iv: [0, 0, 0, 0, 0, 0],
      ev: [0, 0, 0, 0, 0, 0],
      nat: 'Hardy',
      pi: -1,
      mi: -1,
      ab: (p.ab && p.ab[0]) || '',
      it: '',
      sh: Boolean(o.shiny),
      hint: o.hint || (o.guideGift ? '' : encounterHint(p.i, lv, zone)),
      isEgg: o.kind === 'egg' || Boolean(o.isEgg),
      cat,
    };
    if (o.guideGift !== undefined) {
      payload.guideGift = o.guideGift;
    }
    openDexModal(p.i, '', restoreScroll, payload, o.anchorsTried);
  }

  const showStaticChoices = (
    zid: number | string,
    pinIdx: number,
    choices: Array<{ id: number; level: number }>,
    restoreScroll?: number,
  ): void => {
    const zone = MAPS_META[String(zid)]?.t || '';
    const actions = choices
      .map(
        ({ id, level }) =>
          `<button type="button" class="gm-walk-btn" data-static-id="${id}" data-level="${level}" data-zone="${esc(zone)}">${esc(DEX_BY_I[id]?.n || '')} · Lv ${level}</button>`,
      )
      .join('');
    const label = ctx.atlas.getActiveMapPins(zid)?.[pinIdx]?.l || '';
    const ambush = /Foongus/iu.test(label)
      ? `<p>Inspect the fake Poké Ball at the marked spot. The map does not specify which species or level appears.</p>${[
          'foongus',
          'amoonguss',
        ]
          .map((name) => {
            const monId = DEX_BY_NAME[name];
            return `<button type="button" class="gm-walk-btn" data-dex="${monId ?? ''}">${esc((monId !== undefined ? DEX_BY_I[monId]?.n : undefined) || name)}</button>`;
          })
          .join('')}`
      : esc(label);
    ctx.modalShell.showGuideModal(
      'STATIC ENCOUNTER',
      zone,
      `<div class="flex flex-wrap gap-3 p-4">${actions || ambush}</div>`,
      { t: 'static', zid, pinIdx },
      'static',
      restoreScroll,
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
  };

  function openStaticFromAtlasPin(zid: number | string, pinIdx: number, restoreScroll?: number): void {
    if (!coreReady || !dexReady) {
      ctx.modalShell.prepareModal(
        () => {
          openStaticFromAtlasPin(zid, pinIdx, restoreScroll);
        },
        { anchors: true, extras: true },
      );
      return;
    }
    const pins = ctx.atlas.getActiveMapPins(zid);
    const p = pins && pins[pinIdx];
    if (!p || (p.k !== 'static' && p.k !== 'gift')) {
      return;
    }
    const lbl = cleanPin(p.l || '');
    if (p.k === 'static') {
      const zone = MAPS_META[String(zid)]?.t || '';
      const choices = staticChoices(lbl, DEX_BY_NAME);
      if (choices.length === 1 && choices[0]) {
        const { id, level } = choices[0];
        openStaticEncounterModal(id, { lv: level, zone }, restoreScroll);
        return;
      }
      showStaticChoices(zid, pinIdx, choices, restoreScroll);
      return;
    }
    const m = /^(?:Static|Gift)\s*:\s*(.+?)(?:\s*\((?:Lv\.?\s*)?(\d+)(?:\s*[–-]\s*\d+)?\))?\s*$/i.exec(lbl);
    const name = (m?.[1] || lbl.replace(/^(?:Static|Gift)\s*:\s*/i, '')).trim();
    const lv = m && m[2] ? Number(m[2]) : 0;
    const nk = normalizeKey(name);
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
    openStaticEncounterModal(
      pidx,
      {
        lv,
        zone: cleanPin(p.s || '') || undefined,
        kind: p.k,
        cat: p.k === 'gift' ? 'Gift Pokémon' : 'Static Encounter',
        hint: cleanPin(p.s || ''),
        title: p.k === 'gift' ? 'Gift Pokémon' : 'Static Encounter',
      },
      restoreScroll,
    );
  }

  function openStaticFromLegCard(card: HTMLElement | null | undefined): void {
    if (!card) {
      return;
    }
    const pidx = Number(card.dataset['dex']);
    if (!pidx) {
      return;
    }
    let lv = Number(card.dataset['staticLv']);
    if (!Number.isFinite(lv) || lv <= 0) {
      const pill = (card.querySelector('.gp-lv-pill')?.textContent || '').trim();
      const m = pill.match(/Lv\.?\s*(\d+)/i);
      lv = m ? Number(m[1]) : 0;
    }
    const zoneAttr = (card.dataset['staticZone'] || '').trim();
    const catEl = card.querySelector('.dex-cat');
    let zone = zoneAttr;
    let cat = (card.dataset['staticCat'] || '').trim();
    if (catEl) {
      const raw = (catEl.textContent || '').replace(/^📍\s*/, '').trim();
      const parts = raw.split(/\s*·\s*/);
      if (!zone) {
        zone = (parts[0] || '').trim();
      }
      if (!cat) {
        cat = (parts[1] || card.querySelector('.leg-cat-tag')?.textContent || '').trim();
      }
    }
    const kind = (card.dataset['staticKind'] || card.dataset['cat'] || 'static').toLowerCase();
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

  /** Trade IVs in ROM order HP/Atk/Def/Spe/SpA/SpD → display order HP/Atk/Def/SpA/SpD/Spe. */

  function openTradeMonFromEl(el: HTMLElement | null | undefined, restoreScroll?: number, triedExtras = false): void {
    if (!el) {
      return;
    }
    const pidx = Number(el.dataset['dex']);
    if (!pidx) {
      return;
    }
    if (!coreReady || !dexReady) {
      ctx.modalShell.prepareModal(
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
    const mvs = movesAtLevel(p.ls || [], lv);
    const where = loc || 'In-Game Trade';
    openDexModal(
      p.i,
      '',
      restoreScroll,
      {
        kind: 'trade',
        f: '',
        tid: 0,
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
        itKey: normalizeKey(item),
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

  function openDexModal(
    pidx: number,
    trMonKey?: string,
    restoreScroll?: number,
    customMon?: ScaledTrainerMon | null,
    triedExtras = false,
    cardMode?: string,
    shiny = false,
  ): void {
    const needTrainers = Boolean(trMonKey || customMon?.tid);
    const needExtras = !triedExtras && (!getTutorsSync() || !getWildHeldSync());
    if (!coreReady || !dexReady || (needTrainers && !trMonsReady) || needExtras) {
      ctx.modalShell.prepareModal(
        () => {
          openDexModal(pidx, trMonKey, restoreScroll, customMon, true, cardMode, shiny);
        },
        {
          trainers: needTrainers,
          extras: needExtras,
        },
      );
      return;
    }
    const rawTm = trMonKey ? getTrainerMons()[trMonKey] : null;
    let tm: ScaledTrainerMon | null = customMon || null;
    if (rawTm) {
      tm = { ...getScaledMon(rawTm, cardMode) };
      if (cardMode !== undefined) {
        tm.cardMode = cardMode;
      }
    }
    if (tm && trMonKey) {
      tm._slot = trMonKey.split(':')[1] || '';
      tm._tmk = trMonKey;
    }
    const p =
      (pidx !== undefined && pidx !== null ? DEX_BY_I[pidx] : null) ||
      (tm ? DEX_BY_I[tm.i] : null) ||
      (pidx === undefined && !trMonKey && !tm ? (DEX[0] ?? null) : null);
    if (!p) {
      return;
    }
    const gm = document.querySelector('#guide-modal');
    const alreadyDex = isHtmlElement(gm) && isModalOpen(gm) && gm.dataset['mtype'] === 'dex';
    let wantTab = alreadyDex ? mstate.dexActiveTab : 'ls';
    if (tm?.mvs?.length) {
      wantTab = 'act';
    }
    const initShiny = shiny || Boolean(tm?.sh);
    const ready = mstate.preparedEncounter;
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
    mstate.dexActiveTab = sheet.activeTab;
    const isGift = Boolean(tm?.kind === 'gift');
    const isStatic = Boolean(tm?.kind === 'static');
    const isTrade = Boolean(tm?.kind === 'trade');
    const isParty = Boolean(tm?.kind === 'party');
    const kicker = dexKicker(tm, p.ct);
    let title = `#${String(p.d).padStart(3, '0')} ${p.n}`;
    if (tm) {
      if (isGift) {
        title = `${p.n}  -  Lv ${tm.lv || 1}${tm.isEgg ? ' (Egg)' : ''}`;
      } else if (isStatic) {
        title = `${p.n}  -  Lv ${tm.lv || '?'}${tm.md ? ` · ${tm.md}` : ''}`;
      } else if (isTrade) {
        title = `${p.n}  -  Lv ${tm.lv || '?'}${tm.tr ? ` · ${sanitizeTrainerLabel(tm.tr)}` : ''}`;
      } else if (isParty) {
        title = `${tm.nick && tm.nick !== p.n ? `${tm.nick} (${p.n})` : p.n}  -  Lv ${tm.lv || 50}`;
      } else {
        title = `${p.n}  -  Lv ${tm.lv}`;
      }
    }
    const dexHist: ModalHistoryEntry = {
      t: 'dex',
      i: p.i,
      tr: trMonKey || '',
      shiny,
      cm: customMon ? tm : null,
    };
    if (cardMode !== undefined) {
      dexHist.cardMode = cardMode;
    }
    const dexCaught = isTrk(`mon:${p.i}`);
    const hdrCatchHtml =
      p.m || p.nt
        ? ''
        : `<label class="trk-pill-lbl trk-action-pill dex-hero-chk max-[720px]:h-7 max-[720px]:px-2.5 max-[720px]:text-[11px]${dexCaught ? ' trk-done' : ''}" data-trk-verb-idle="Caught" data-trk-verb-done="Caught" onclick="event.stopPropagation();if(event.detail>0&&document.activeElement&&typeof document.activeElement.blur==='function')document.activeElement.blur()" title="${dexCaught ? 'Caught: click to unmark (D)' : 'Mark Caught (D)'}" aria-label="${dexCaught ? 'Caught: click to unmark' : 'Mark Caught'}"><input type="checkbox" class="trk-cb" data-trk="mon:${p.i}"${dexCaught ? ' checked' : ''}><span class="trk-pill-txt" data-trk-idle="Caught" data-trk-done="Caught">Caught</span><kbd class="trk-kbd max-[720px]:hidden" aria-hidden="true">D</kbd></label>`;
    const hdrEncounterHtml = sheet.encounterAnchor
      ? `<button type="button" class="gm-walk-btn is-sm" data-guide-jump="${esc(sheet.encounterAnchor)}" title="Jump to encounter (J)" aria-label="Jump to encounter"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Encounter</span><kbd class="trk-kbd max-[720px]:hidden" aria-hidden="true">J</kbd></button>`
      : '';
    const dexNavHtml = `${renderDexNavBars(p, tm)}${hdrEncounterHtml}${hdrCatchHtml}`;
    const prepared = ctx.modalShell.showGuideModal(
      kicker,
      title,
      sheet.body,
      dexHist,
      'dex',
      restoreScroll,
      dexNavHtml,
      sheet.foot,
    );
    if (isHtmlElement(gm)) {
      const gmNav = gm.querySelector('#gm-nav');
      if (isHtmlElement(gmNav)) {
        gmNav.innerHTML = replaceUiEmojis(dexNavHtml);
        gmNav.classList.toggle('has-nav', Boolean(dexNavHtml));
      }
      const gmShell = gm.querySelector<HTMLElement>('.gm-shell');
      if (gmShell) {
        gmShell.focus({ preventScroll: true });
      }
    }
    if (gm) {
      for (const pane of gm.querySelectorAll('table[data-mv-pane]:not(.active)')) {
        if (!isHtmlElement(pane)) {
          continue;
        }
        const mvPane = pane.dataset['mvPane'];
        const render = mvPane ? sheet.renderRows[mvPane] : undefined;
        if (render) {
          deferredRows.set(pane, render);
        }
      }
    }
    const heroSprBtn = document.querySelector('#dex-hero-spr-btn');
    if (isHtmlElement(heroSprBtn)) {
      _applyDexHeroSprite(heroSprBtn, initShiny);
    }
    if (isHtmlElement(gm)) {
      // Editorial V2 Pokédex Modal: Fraunces species title + JetBrains Mono #dex & BST
      const gmKickerEl = gm.querySelector<HTMLElement>('#gm-kicker');
      if (gmKickerEl) {
        gmKickerEl.style.fontFamily = 'var(--font-mono)';
        gmKickerEl.style.letterSpacing = '0.1em';
      }
      const gmTitleEl = gm.querySelector<HTMLElement>('#gm-title');
      if (gmTitleEl) {
        gmTitleEl.style.fontFamily = 'var(--font-display)';
        gmTitleEl.style.fontVariationSettings = '"opsz" 48, "wght" 750, "SOFT" 0, "WONK" 0';
        gmTitleEl.style.letterSpacing = '-0.02em';
        gmTitleEl.style.fontSize = 'clamp(15px, 3.6vw, 18px)';
        if (!tm) {
          const dexNo = `#${String(p.d).padStart(3, '0')}`;
          gmTitleEl.innerHTML = `<span class="font-mono text-[0.78em] font-bold text-muted-foreground tracking-normal tabular-nums mr-1.5">${esc(dexNo)}</span> <span>${esc(p.n)}</span>`;
        }
      }
      for (const bstHdrSpan of gm.querySelectorAll<HTMLElement>('.dex-col-l .bp-sec-hdr > span:last-child')) {
        if (bstHdrSpan.textContent?.includes('BST')) {
          bstHdrSpan.classList.add('font-mono', 'tabular-nums', 'tracking-tight');
        }
      }
      // Sleek matte Swiss Editorial 4px data bars
      const statRowEls = gm.querySelectorAll<HTMLTableRowElement>('.bp-stat-tbl tbody tr:not(.tot-row)');
      statRowEls.forEach((row, idx) => {
        const baseVal = (tm && Array.isArray(tm.bs) ? tm.bs[idx] : p.st?.[idx]) ?? 0;
        const pct = Math.min(100, Math.round((baseVal / 160) * 1000) / 10);
        const tierCls = baseVal >= 115 ? 'tier-god' : baseVal >= 90 ? 'tier-hi' : baseVal >= 60 ? 'tier-md' : 'tier-lo';
        const track = row.querySelector<HTMLElement>('.sbar-track');
        if (track) {
          track.className = 'sbar-track relative h-[4px] bg-[var(--border)] rounded-[1px] overflow-hidden';
          track.style.backgroundImage = 'none';
        }
        const fill = row.querySelector<HTMLElement>('.sbar-fill');
        if (fill) {
          fill.style.background = '';
          fill.style.width = `${pct}%`;
          fill.className = `sbar-fill rounded-[1px] ${tierCls}`;
        }
      });
      for (const numCell of gm.querySelectorAll<HTMLElement>('.bp-stat-tbl td.num')) {
        numCell.classList.add('font-mono', 'tabular-nums');
      }
    }
    if (!prepared) {
      balanceDexSheetCols();
    }
  }

  function toggleDexEditorialArt(edArtToggle: HTMLElement): void {
    const entryBar = edArtToggle.closest('.dex-entry-bar');
    const sprBtn = entryBar?.querySelector<HTMLElement>('#dex-hero-spr-btn');
    const img = sprBtn?.querySelector<HTMLImageElement>('#dex-hero-spr-img');
    const cvs = sprBtn?.querySelector<HTMLCanvasElement>('#dex-hero-spr-cvs');
    const shinyToggle = entryBar?.querySelector<HTMLElement>('[data-dex-shiny-toggle]');
    const artSrc = edArtToggle.dataset['edArtSrc'] || '';
    const artAlt = edArtToggle.dataset['edArtAlt'] || '';
    if (sprBtn && img && artSrc) {
      const nextArt = sprBtn.dataset['edArtActive'] !== '1';
      sprBtn.dataset['edArtActive'] = nextArt ? '1' : '0';
      edArtToggle.classList.toggle('is-active', nextArt);
      edArtToggle.setAttribute('aria-pressed', nextArt ? 'true' : 'false');
      const lblSpan = edArtToggle.querySelector('span');
      if (lblSpan) {
        lblSpan.textContent = nextArt ? 'Sprite' : 'Artwork';
      }
      if (nextArt) {
        _stopDexRomAnim();
        ++_dexAnimToken;
        if (cvs) {
          cvs.hidden = true;
        }
        img.hidden = false;
        img.classList.remove('ed-pixel-sprite');
        img.classList.add('ed-sugimori-art', 'w-full', 'h-full', 'object-contain');
        img.src = artSrc;
        if (artAlt) {
          img.alt = artAlt;
        }
        sprBtn.classList.remove('shiny-box');
        if (shinyToggle) {
          shinyToggle.classList.remove('is-active');
          shinyToggle.setAttribute('aria-pressed', 'false');
        }
      } else {
        img.classList.add('ed-pixel-sprite');
        img.classList.remove('ed-sugimori-art', 'w-full', 'h-full', 'object-contain');
        _applyDexHeroSprite(sprBtn, sprBtn.dataset['shiny'] === '1');
      }
    }
  }

  return {
    renderDexSheet,
    switchDexMvTab,
    balanceDexSheetCols,
    stopDexRomAnim: _stopDexRomAnim,
    toggleDexModalShiny,
    toggleDexEditorialArt,
    openStaticEncounterModal,
    openStaticFromAtlasPin,
    openStaticFromLegCard,
    openTradeMonFromEl,
    openDexModal,
  };
}
