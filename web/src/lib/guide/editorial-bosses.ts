import { BLANK_GIF, MON_IMG, TYPES, TYPE_EFF, esc } from '../assets';
import { MOVES, getTrainerMons } from '../data';
import { formatGenderBadgeHtml } from '../profile/battle-wire';
import { isElement, isHtmlElement } from '../dom-guards';
import {
  BOSS_ACE_ART,
  DEX_EDITORIAL_ART,
  TRAINER_PORTRAIT_ART,
  getEditorialArtUrl,
  getTrainerArtUrl,
  getTrainerArtWrapPolygon,
  resolveBossGymAccent,
  resolveTrainerArtSlug,
} from '../editorial-art';
import { computeMonDefense } from '../trainer-dossier';
import type { DossierMonInput } from '../trainer-dossier';
import type { DexEntry, Difficulty, MoveRow, Starter, TrainerMon, TrainerRec } from '../types';
import type { EditorialScoutingContext } from './editorial';

export interface EditorialHydrationContext extends EditorialScoutingContext {
  readonly trMons?: Readonly<Record<string, TrainerMon>> | undefined;
  readonly trDb?: Readonly<Record<string, TrainerRec>> | undefined;
  readonly dexDb?: ReadonlyArray<DexEntry> | Readonly<Record<string, DexEntry>> | undefined;
  readonly movesDb?: ReadonlyArray<MoveRow> | Readonly<Record<string, MoveRow>> | undefined;
  readonly activeStarter?: Starter | undefined;
  readonly setStarter?: ((st: Starter, anchorEl?: Element | null) => void) | undefined;
  readonly setDifficulty?: ((diff: Difficulty, anchorEl?: Element | null) => void) | undefined;
}

export type V2MoveCategory = 'PHY' | 'SPC' | 'STA' | '';

export interface V2MoveEntry {
  readonly id: string;
  readonly name: string;
  readonly type: string;
  readonly power: string;
  readonly stab: boolean;
  readonly cat?: V2MoveCategory | undefined;
}

export interface V2StatEntry {
  readonly label: string;
  readonly value: number;
  readonly mod: 'up' | 'dn' | '';
}

export interface V2RosterMon {
  readonly trMonKey: string;
  readonly slotIdx: number;
  readonly dexId: number;
  readonly monKey: string;
  readonly name: string;
  readonly gender?: number | undefined;
  readonly lv: number;
  readonly lvBase: number;
  readonly lvTid: string;
  readonly lvDelta: number;
  readonly types: ReadonlyArray<string>;
  readonly ability: string;
  readonly abilityKey: string;
  readonly item: string;
  readonly itemKey: string;
  readonly stats: ReadonlyArray<V2StatEntry>;
  readonly moves: ReadonlyArray<V2MoveEntry>;
  readonly isLead: boolean;
  readonly isAce: boolean;
}

interface V2PlaybookCounterChip {
  readonly label: string;
  readonly attrName: 'data-move-link' | 'data-item-link' | 'data-ab-link' | '';
  readonly attrVal: string;
}

interface V2PlaybookCounterCard {
  readonly dexId: string;
  readonly monKey: string;
  readonly name: string;
  readonly ability: string;
  readonly abilityKey: string;
  readonly locationHtml: string;
  readonly moveChips: ReadonlyArray<V2PlaybookCounterChip>;
  readonly movesHtml: string;
  readonly roleHtml: string;
}

interface V2PlaybookSection {
  readonly kicker: string;
  readonly html: string;
}

interface V2PlaybookPlan {
  readonly title: string;
  readonly tag: string;
  readonly sections: ReadonlyArray<V2PlaybookSection>;
  readonly counters: ReadonlyArray<V2PlaybookCounterCard>;
}

interface ExtractedBossSpread {
  readonly bossId: string;
  readonly bossSlug: string;
  readonly name: string;
  readonly subtitle: string;
  readonly location: string;
  readonly kicker: string;
  readonly badgeName: string;
  readonly typeLabel: string;
  readonly gymAccent: string;
  readonly trainerSlug: string | null;
  readonly primaryTid: string;
  readonly chalTid: string;
  readonly easyTid: string;
  readonly normalCap: number;
  readonly challengeCap: number;
  readonly easyCap: number;
  readonly rewardHtml: string;
  readonly quote: string;
  readonly storyDeckHtml: string;
  readonly storyExtraHtml: string;
  readonly arenaBriefHtml: string;
  readonly dossierFullHtml: string;
  readonly plans: ReadonlyArray<V2PlaybookPlan>;
  readonly domRosters: Readonly<Record<Difficulty, ReadonlyArray<V2RosterMon>>>;
  hydratedRosters: Record<Difficulty, ReadonlyArray<V2RosterMon>>;
  lastHydratedReady: boolean;
}

const STAT_SHORT_LABELS = ['HP', 'ATK', 'DEF', 'SPA', 'SPD', 'SPE'] as const;

const bossSpreadStore = new WeakMap<HTMLElement, ExtractedBossSpread>();

export function normalizeTypeSlug(raw: string): string {
  const clean = raw
    .trim()
    .toLowerCase()
    .replaceAll(/[^a-z]/g, '');
  return clean || 'normal';
}

export function formatMovePower(raw: string | number | undefined): string {
  if (raw === undefined || raw === null) {
    return '-';
  }
  const str = String(raw).trim();
  if (!str || str === '0') {
    return '-';
  }
  if (str === '1' || str.toLowerCase() === 'var') {
    return 'Var';
  }
  if (!/^\d+$/.test(str)) {
    return '-';
  }
  return str;
}

function parseSlotIndex(trMonKey: string, fallbackIdx: number): number {
  const colonIdx = trMonKey.lastIndexOf(':');
  if (colonIdx !== -1) {
    const parsed = Number.parseInt(trMonKey.slice(colonIdx + 1), 10);
    if (Number.isFinite(parsed) && parsed >= 0) {
      return parsed;
    }
  }
  return fallbackIdx;
}

function parseLeadingInt(raw: string | null | undefined): number {
  const match = /\d+/.exec(String(raw ?? ''));
  if (!match) {
    return 0;
  }
  const n = Number.parseInt(match[0], 10);
  return Number.isFinite(n) ? n : 0;
}

function extractTypeNameFromIcon(icon: Element | null): string {
  if (!icon) {
    return 'Normal';
  }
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

function cleanInlineText(raw: string | null | undefined): string {
  return String(raw ?? '')
    .replaceAll('\u00a0', ' ')
    .replaceAll('\u246d', '♂')
    .replaceAll('\u246e', '♀')
    .replaceAll(/\s+/g, ' ')
    .trim();
}

function stripSurroundingQuotes(raw: string): string {
  return raw
    .trim()
    .replace(/^["'\u201c\u2018]+/, '')
    .replace(/["'\u201d\u2019]+$/, '')
    .trim();
}

function resolveDexIdFromMonKey(monKey: string): number {
  const m = /^(\d+)/.exec(monKey);
  if (!m?.[1]) {
    return 0;
  }
  const n = Number.parseInt(m[1], 10);
  return Number.isFinite(n) ? n : 0;
}

function parseSingleMonCard(card: HTMLElement, domIdx: number): V2RosterMon {
  const trMonKey = card.dataset['trmon'] || '';
  const slotIdx = parseSlotIndex(trMonKey, domIdx);
  const isAceCard = card.classList.contains('ace-card') || Boolean(card.querySelector('.ace-tag'));
  const img = card.querySelector<HTMLImageElement>('img[data-mon], img.mcb-spr, img.mon-spr');
  const monKey = img?.dataset['mon'] || '';

  const spEl = card.querySelector('.mcb-sp');
  let name = cleanInlineText(spEl?.textContent);
  if (!name) {
    const monNameEl = card.querySelector('.mon-name');
    if (monNameEl) {
      const clone = monNameEl.cloneNode(true);
      if (isElement(clone)) {
        clone.querySelectorAll('.mon-lv, .ace-tag, .ed-lead-tag, button').forEach((n) => {
          n.remove();
        });
        name = cleanInlineText(clone.textContent);
      }
    }
  }
  if (!name) {
    name = cleanInlineText(img?.alt) || `Slot ${slotIdx + 1}`;
  }

  const lvEl = card.querySelector<HTMLElement>('.mon-lv');
  const lvBase = parseLeadingInt(lvEl?.dataset['lvB'] || lvEl?.textContent);
  const lv = parseLeadingInt(lvEl?.textContent) || lvBase;
  const lvTid = lvEl?.dataset['lvTid'] || (trMonKey.includes(':') ? trMonKey.split(':')[0] || '' : '');
  const lvDelta = Number.parseInt(lvEl?.dataset['lvD'] || '0', 10) || 0;

  const types: Array<string> = [];
  card.querySelectorAll('.mon-types i, .mcb-subrow .mon-types i').forEach((ic) => {
    const tName = extractTypeNameFromIcon(ic);
    if (tName && !types.includes(tName)) {
      types.push(tName);
    }
  });

  const abEl = card.querySelector<HTMLElement>('[data-ab-link]');
  const ability = cleanInlineText(abEl?.textContent);
  const abilityKey = abEl?.dataset['abLink'] || '';

  const itemEl = card.querySelector<HTMLElement>('[data-item-link]');
  const item = cleanInlineText(itemEl?.textContent);
  const itemKey = itemEl?.dataset['itemLink'] || '';

  const stats: Array<V2StatEntry> = [];
  const barRows = card.querySelectorAll<HTMLElement>('.mcb-bars > .mcb-bar-row');
  if (barRows.length >= 6) {
    for (let i = 0; i < 6; i++) {
      const row = barRows[i];
      const lbl = STAT_SHORT_LABELS[i] ?? 'HP';
      const val = parseLeadingInt(row?.querySelector('.mcb-bval')?.textContent);
      const mod: 'up' | 'dn' | '' = row?.classList.contains('ms-plus')
        ? 'up'
        : row?.classList.contains('ms-minus')
          ? 'dn'
          : '';
      stats.push({ label: lbl, value: val, mod });
    }
  } else {
    const cells = card.querySelectorAll<HTMLElement>('.ms-grid > .ms-cell');
    for (let i = 0; i < 6; i++) {
      const cell = cells[i];
      const lbl = STAT_SHORT_LABELS[i] ?? 'HP';
      const val = parseLeadingInt(cell?.querySelector('.ms-val')?.textContent);
      const mod: 'up' | 'dn' | '' = cell?.classList.contains('ms-plus')
        ? 'up'
        : cell?.classList.contains('ms-minus')
          ? 'dn'
          : '';
      stats.push({ label: lbl, value: val, mod });
    }
  }

  const monTypeSlugs = new Set<string>();
  for (const tp of types) {
    monTypeSlugs.add(normalizeTypeSlug(tp));
  }

  const moves: Array<V2MoveEntry> = [];
  const moveEls = card.querySelectorAll<HTMLElement>('.mcb-mv-list > .mcb-mv, .mv-list > .mv-row');
  for (let i = 0; i < moveEls.length && moves.length < 4; i++) {
    const mvEl = moveEls[i];
    if (!mvEl) {
      continue;
    }
    const mvId = mvEl.dataset['moveLink'] || '';
    const mvType = extractTypeNameFromIcon(mvEl.querySelector('i.t-img-sm'));
    const mvName = cleanInlineText(mvEl.querySelector('.mcb-mv-nm, .mv-nm')?.textContent);
    const rawBp = cleanInlineText(mvEl.querySelector('.mcb-mv-bp, .mv-bp')?.textContent);
    const power = formatMovePower(rawBp);
    const isStatus = power === '-' || Boolean(mvEl.querySelector('.cat-bg-0'));
    const cat: V2MoveCategory = mvEl.querySelector('.cat-bg-1')
      ? 'PHY'
      : mvEl.querySelector('.cat-bg-2')
        ? 'SPC'
        : isStatus
          ? 'STA'
          : '';
    const explicitStab = Boolean(mvEl.querySelector('.mcb-stab'));
    const inferredStab = !isStatus && monTypeSlugs.has(normalizeTypeSlug(mvType));
    if (mvName) {
      moves.push({
        id: mvId,
        name: mvName,
        type: mvType,
        power,
        stab: explicitStab || inferredStab,
        cat,
      });
    }
  }

  const dexId = parseLeadingInt(card.dataset['dex']) || resolveDexIdFromMonKey(monKey);
  const rawDomGender = card.dataset['gender'];
  let parsedGender: number | undefined;
  if (rawDomGender === '0' || rawDomGender === '1' || rawDomGender === '2') {
    parsedGender = Number(rawDomGender);
  } else if (trMonKey) {
    const tmGender = getTrainerMons()[trMonKey]?.g;
    if (tmGender === 0 || tmGender === 1 || tmGender === 2) {
      parsedGender = tmGender;
    }
  }

  return {
    trMonKey,
    slotIdx,
    dexId,
    monKey,
    name,
    gender: parsedGender,
    lv,
    lvBase: lvBase || lv,
    lvTid,
    lvDelta,
    types,
    ability,
    abilityKey,
    item,
    itemKey,
    stats,
    moves,
    isLead: slotIdx === 0,
    isAce: isAceCard,
  };
}

export function parseMonCardsFromDom(container: Element): Array<V2RosterMon> {
  const cards = container.querySelectorAll<HTMLElement>('.mon-card');
  const parsed: Array<V2RosterMon> = [];
  cards.forEach((card, idx) => {
    parsed.push(parseSingleMonCard(card, idx));
  });
  parsed.sort((a, b) => a.slotIdx - b.slotIdx);
  if (parsed.length > 0 && !parsed.some((m) => m.isAce)) {
    const lastIdx = parsed.length - 1;
    const last = parsed[lastIdx];
    if (last) {
      parsed[lastIdx] = { ...last, isAce: true };
    }
  }
  return parsed;
}

function mapMoveCategoryCode(catNum: number | undefined): V2MoveCategory {
  if (catNum === 1) {
    return 'PHY';
  }
  if (catNum === 2) {
    return 'SPC';
  }
  if (catNum === 0) {
    return 'STA';
  }
  return '';
}

function resolveMoveCategory(mv: V2MoveEntry, ctx?: EditorialHydrationContext): V2MoveCategory {
  if (mv.cat) {
    return mv.cat;
  }
  if (mv.id) {
    const mvId = Number.parseInt(mv.id, 10);
    const row =
      (Number.isFinite(mvId) ? lookupMoveRow(ctx?.movesDb, mvId) : undefined) ??
      MOVES[mv.id] ??
      (Number.isFinite(mvId) ? MOVES[String(mvId)] : undefined);
    if (row) {
      return mapMoveCategoryCode(Number(row[2]));
    }
  }
  if (mv.power === '-') {
    return 'STA';
  }
  return '';
}

function isReadonlyArray<T>(val: ReadonlyArray<T> | Readonly<Record<string, T>>): val is ReadonlyArray<T> {
  return Array.isArray(val);
}

function lookupMoveRow(movesDb: EditorialHydrationContext['movesDb'], moveId: number): MoveRow | undefined {
  if (!movesDb) {
    return undefined;
  }
  if (isReadonlyArray(movesDb)) {
    return movesDb[moveId];
  }
  return movesDb[String(moveId)];
}

function lookupDexEntry(dexDb: EditorialHydrationContext['dexDb'], idx: number): DexEntry | undefined {
  if (!dexDb) {
    return undefined;
  }
  if (isReadonlyArray(dexDb)) {
    return dexDb[idx];
  }
  return dexDb[String(idx)];
}

function normalizeLinkKey(raw: string): string {
  return raw
    .trim()
    .toLowerCase()
    .replaceAll(/[^a-z0-9]/g, '');
}

function buildRosterFromDossierMons(
  mons: ReadonlyArray<DossierMonInput>,
  ctx: EditorialHydrationContext,
  fallbackMap: ReadonlyMap<string, V2RosterMon>,
): Array<V2RosterMon> {
  const typesList = ctx.types.length > 0 ? ctx.types : TYPES;
  const out: Array<V2RosterMon> = [];
  const lastIdx = mons.length - 1;

  for (let i = 0; i < mons.length; i++) {
    const item = mons[i];
    if (!item) {
      continue;
    }
    const { k, tm, p } = item;
    const domFallback = fallbackMap.get(k);
    const slotIdx = parseSlotIndex(k, i);
    const monTypes: Array<string> = [];
    const typeIndices = p?.t ?? [];
    for (const ti of typeIndices) {
      const tName = typesList[ti];
      if (tName) {
        monTypes.push(tName);
      }
    }
    const resolvedTypes = monTypes.length > 0 ? monTypes : (domFallback?.types ?? ['Normal']);
    const monTypeSlugs = new Set<string>();
    for (const tp of resolvedTypes) {
      monTypeSlugs.add(normalizeTypeSlug(tp));
    }

    const stats: Array<V2StatEntry> = [];
    for (let si = 0; si < 6; si++) {
      const lbl = STAT_SHORT_LABELS[si] ?? 'HP';
      const val = Number(tm.st?.[si] ?? domFallback?.stats[si]?.value ?? 0);
      const mod: 'up' | 'dn' | '' =
        si > 0 && tm.pi === si ? 'up' : si > 0 && tm.mi === si && tm.mi !== tm.pi ? 'dn' : '';
      stats.push({ label: lbl, value: val, mod });
    }

    let moves: ReadonlyArray<V2MoveEntry> = domFallback?.moves ?? [];
    if (ctx.movesDb && Array.isArray(tm.mvs) && tm.mvs.length > 0) {
      const hydratedMoves: Array<V2MoveEntry> = [];
      for (let mi = 0; mi < tm.mvs.length && hydratedMoves.length < 4; mi++) {
        const mvId = tm.mvs[mi];
        if (mvId === undefined || mvId <= 0) {
          continue;
        }
        const row = lookupMoveRow(ctx.movesDb, mvId);
        if (!row) {
          continue;
        }
        const mvName = String(row[0] ?? '').trim();
        const mvTypeName = typesList[Number(row[1])] || 'Normal';
        const mvCat = Number(row[2] ?? 0);
        const rawPower = Number(row[3] ?? 0);
        const power = mvCat === 0 ? '-' : formatMovePower(rawPower);
        const stab = mvCat !== 0 && monTypeSlugs.has(normalizeTypeSlug(mvTypeName));
        if (mvName) {
          hydratedMoves.push({
            id: String(mvId),
            name: mvName,
            type: mvTypeName,
            power,
            stab,
            cat: mapMoveCategoryCode(mvCat),
          });
        }
      }
      if (hydratedMoves.length > 0) {
        moves = hydratedMoves;
      }
    }

    const ability = cleanInlineText(tm.ab) || domFallback?.ability || '';
    const heldItem = cleanInlineText(tm.it) || domFallback?.item || '';
    const isAce = i === lastIdx && mons.length > 0;
    const monGender = tm.g ?? domFallback?.gender;

    out.push({
      trMonKey: k,
      slotIdx,
      dexId: p?.d ?? domFallback?.dexId ?? resolveDexIdFromMonKey(p?.s || domFallback?.monKey || ''),
      monKey: p?.s || domFallback?.monKey || '',
      name: p?.n || domFallback?.name || `Slot ${slotIdx + 1}`,
      gender: monGender,
      lv: Number(tm.lv) || domFallback?.lv || 0,
      lvBase: Number(tm.baseLv ?? tm.lv) || domFallback?.lvBase || 0,
      lvTid: String(tm.tid || domFallback?.lvTid || ''),
      lvDelta: Number(tm.lvDelta ?? tm.dd ?? domFallback?.lvDelta ?? 0),
      types: resolvedTypes,
      ability,
      abilityKey: domFallback?.abilityKey || normalizeLinkKey(ability),
      item: heldItem,
      itemKey: domFallback?.itemKey || normalizeLinkKey(heldItem),
      stats,
      moves,
      isLead: slotIdx === 0,
      isAce,
    });
  }

  out.sort((a, b) => a.slotIdx - b.slotIdx);
  return out;
}

export function resolveRosterFromContext(
  tid: string,
  diff: Difficulty,
  ctx: EditorialHydrationContext | undefined,
  fallback: ReadonlyArray<V2RosterMon>,
): Array<V2RosterMon> {
  if (!ctx || !tid) {
    return [...fallback];
  }
  const fallbackMap = new Map<string, V2RosterMon>();
  for (const m of fallback) {
    if (m.trMonKey) {
      fallbackMap.set(m.trMonKey, m);
    }
  }

  if (ctx.dataReady) {
    const tr = ctx.getTrainer(tid) ?? ctx.trDb?.[tid];
    if (tr) {
      const party = ctx.getTrainerParty(tr, diff);
      if (party.length > 0) {
        return buildRosterFromDossierMons(party, ctx, fallbackMap);
      }
      if (ctx.trMons && Array.isArray(tr.k) && tr.k.length > 0) {
        const direct: Array<DossierMonInput> = [];
        for (const k of tr.k) {
          const tm = ctx.trMons[k];
          if (!tm) {
            continue;
          }
          const p = lookupDexEntry(ctx.dexDb, tm.i);
          direct.push({ k, tm, p });
        }
        if (direct.length > 0) {
          return buildRosterFromDossierMons(direct, ctx, fallbackMap);
        }
      }
    }
  }

  return [...fallback];
}

function getEffectiveTypeIndexMap(types: ReadonlyArray<string>): Map<string, number> {
  const map = new Map<string, number>();
  for (let i = 0; i < types.length; i++) {
    const name = types[i];
    if (name) {
      map.set(normalizeTypeSlug(name), i);
    }
  }
  return map;
}

export interface ComputedWeaknessRow {
  readonly ti: number;
  readonly typeName: string;
  readonly typeSlug: string;
  readonly count: number;
  readonly total: number;
  readonly segments: ReadonlyArray<'quad' | 'weak' | 'imm' | ''>;
  readonly segmentTitles: ReadonlyArray<string>;
  readonly weakNames: ReadonlyArray<string>;
}

export function computeV2WeaknessHeat(
  mons: ReadonlyArray<V2RosterMon>,
  types: ReadonlyArray<string> = TYPES,
  typeEff: ReadonlyArray<ReadonlyArray<number>> = TYPE_EFF,
): Array<ComputedWeaknessRow> {
  if (mons.length === 0 || types.length === 0 || typeEff.length === 0) {
    return [];
  }
  const typeIndexMap = getEffectiveTypeIndexMap(types);
  const mutableTypes = [...types];
  const mutableEff = typeEff.map((row) => [...row]);

  const monDefenses = mons.map((mon) => {
    const indices: Array<number> = [];
    for (const tp of mon.types) {
      const idx = typeIndexMap.get(normalizeTypeSlug(tp));
      if (idx !== undefined) {
        indices.push(idx);
      }
    }
    return computeMonDefense(indices, mon.ability, mutableTypes, mutableEff);
  });

  const candidates: Array<{
    readonly row: ComputedWeaknessRow;
    readonly score: number;
    readonly quadCount: number;
  }> = [];

  for (let ti = 0; ti < types.length; ti++) {
    const typeName = types[ti];
    if (!typeName) {
      continue;
    }
    let count = 0;
    let quadCount = 0;
    const segments: Array<'quad' | 'weak' | 'imm' | ''> = [];
    const segmentTitles: Array<string> = [];
    const weakNames: Array<string> = [];

    for (let mi = 0; mi < mons.length; mi++) {
      const mon = mons[mi];
      const def = monDefenses[mi];
      const mult = def?.mults[ti] ?? 1;
      const monName = mon?.name || `Slot ${mi + 1}`;
      if (mult === 0) {
        segments.push('imm');
        segmentTitles.push(`${monName}: Immune`);
      } else if (mult >= 3.5) {
        count += 1;
        quadCount += 1;
        segments.push('quad');
        segmentTitles.push(`${monName}: 4x weak`);
        weakNames.push(`${monName} 4×`);
      } else if (mult >= 1.9) {
        count += 1;
        segments.push('weak');
        segmentTitles.push(`${monName}: 2x weak`);
        weakNames.push(monName);
      } else {
        segments.push('');
        segmentTitles.push(`${monName}: ${mult}x`);
      }
    }

    if (count > 0) {
      candidates.push({
        row: {
          ti,
          typeName,
          typeSlug: normalizeTypeSlug(typeName),
          count,
          total: mons.length,
          segments,
          segmentTitles,
          weakNames,
        },
        score: count * 2 + quadCount,
        quadCount,
      });
    }
  }

  candidates.sort(
    (a, b) => b.score - a.score || b.row.count - a.row.count || b.quadCount - a.quadCount || a.row.ti - b.row.ti,
  );

  const top: Array<ComputedWeaknessRow> = [];
  for (let i = 0; i < candidates.length && top.length < 3; i++) {
    const entry = candidates[i];
    if (entry) {
      top.push(entry.row);
    }
  }
  return top;
}

function abbreviateSpeedLabel(rawName: string): string {
  let label = rawName.trim();
  if (label.length <= 9) {
    return label;
  }
  if (/^Mega\s+/i.test(label)) {
    label = `M-${label.replace(/^Mega\s+/i, '').trim()}`;
  } else if (/^Alolan\s+/i.test(label)) {
    label = `A-${label.replace(/^Alolan\s+/i, '').trim()}`;
  } else if (/^Galarian\s+/i.test(label)) {
    label = `G-${label.replace(/^Galarian\s+/i, '').trim()}`;
  } else if (/^Hisuian\s+/i.test(label)) {
    label = `H-${label.replace(/^Hisuian\s+/i, '').trim()}`;
  } else if (/^Paldean\s+/i.test(label)) {
    label = `P-${label.replace(/^Paldean\s+/i, '').trim()}`;
  }
  if (label.length <= 10) {
    return label;
  }
  return `${label.slice(0, 8)}.`;
}

function buildSpeedRulerHtml(mons: ReadonlyArray<V2RosterMon>): string {
  const seen = new Set<string>();
  const entries: Array<{
    readonly name: string;
    readonly monKey: string;
    readonly speed: number;
    readonly lv: number;
    readonly isAce: boolean;
  }> = [];
  for (const m of mons) {
    const spe = m.stats[5]?.value ?? 0;
    if (spe <= 0) {
      continue;
    }
    const dedupKey = `${m.name.toLowerCase()}:${spe}`;
    if (seen.has(dedupKey)) {
      continue;
    }
    seen.add(dedupKey);
    entries.push({ name: m.name, monKey: m.monKey, speed: spe, lv: m.lv, isAce: m.isAce });
  }
  if (entries.length === 0) {
    return '';
  }

  entries.sort((a, b) => b.speed - a.speed || b.lv - a.lv || Number(b.isAce) - Number(a.isAce));
  const capped = entries.slice(0, 6);
  const maxSpe = Math.max(1, capped[0]?.speed ?? 1);

  const rowsHtml = capped
    .map((entry, idx) => {
      const isFastest = idx === 0;
      const pct = Math.max(12, Math.round((entry.speed / maxSpe) * 100));
      const spr = entry.monKey ? MON_IMG[entry.monKey] || BLANK_GIF : BLANK_GIF;
      const dataMonAttr = entry.monKey ? ` data-mon="${esc(entry.monKey)}"` : '';
      const tip = `${entry.name} (Lv ${entry.lv}): ${entry.speed} Speed`;
      return (
        `<div class="v2-spe-row${entry.isAce ? ' is-ace' : ''}${isFastest ? ' is-fastest' : ''}" title="${esc(tip)}">` +
        `<img class="v2-spe-spr ed-pixel-sprite" src="${esc(spr)}"${dataMonAttr} alt="${esc(entry.name)}" width="24" height="24" loading="lazy" decoding="async">` +
        `<span class="v2-spe-name">${esc(entry.name)}</span>` +
        `<span class="v2-spe-track" aria-hidden="true"><span class="v2-spe-fill" style="width:${pct}%"></span></span>` +
        `<span class="v2-spe-val">${entry.speed}</span>` +
        '</div>'
      );
    })
    .join('');

  return (
    '<div class="v2-speed-sec">' +
    `<div class="v2-speed-hdr"><span>SPEED TIERS (SPE)</span><strong>FASTEST · ${maxSpe} SPE</strong></div>` +
    `<div class="v2-spe-list">${rowsHtml}</div>` +
    '</div>'
  );
}

const DIFF_UPPER_LABEL: Readonly<Record<Difficulty, string>> = {
  easy: 'EASY',
  normal: 'NORMAL',
  challenge: 'CHALLENGE',
};

const MOVE_CAT_TITLE: Readonly<Record<V2MoveCategory, string>> = {
  PHY: 'Physical',
  SPC: 'Special',
  STA: 'Status',
  '': '',
};

const MOVE_CAT_INDEX: Readonly<Record<V2MoveCategory, number>> = {
  PHY: 1,
  SPC: 2,
  STA: 0,
  '': 0,
};

const STAT_MOD_CLASS: Readonly<Record<'up' | 'dn' | '', string>> = {
  up: ' up',
  dn: ' dn',
  '': '',
};

const CAP_STAMP_CLASS: Readonly<Record<Difficulty, string>> = {
  easy: 'v2-cap-stamp is-easy',
  normal: 'v2-cap-stamp is-normal',
  challenge: 'v2-cap-stamp',
};

export function buildScoutingInnerHtml(
  mons: ReadonlyArray<V2RosterMon>,
  diff: Difficulty,
  capLv: number,
  ctx?: EditorialHydrationContext,
  levelPrefix = 'CAP LV',
): string {
  const types = ctx?.types.length ? ctx.types : TYPES;
  const typeEff = ctx?.typeEff.length ? ctx.typeEff : TYPE_EFF;
  const heatRows = computeV2WeaknessHeat(mons, types, typeEff);
  const diffLabel = DIFF_UPPER_LABEL[diff];
  const capText =
    diff === 'easy' && levelPrefix === 'CAP LV'
      ? `NO CAP · ${diffLabel}`
      : capLv > 0
        ? `${levelPrefix} ${capLv} · ${diffLabel}`
        : diffLabel;
  const stampCls = CAP_STAMP_CLASS[diff];

  const colCount = Math.max(1, mons.length);
  const isSixCols = mons.length >= 6;
  const heatSprCls = isSixCols ? 'w-7 h-7' : 'w-8 h-8';
  const heatSprPx = isSixCols ? 28 : 32;
  const monColsHtml =
    heatRows.length > 0 && mons.length > 0
      ? '<div class="v2-heat-hdr">' +
        '<span aria-hidden="true"></span>' +
        `<div class="v2-heat-mons" style="grid-template-columns:repeat(${colCount},minmax(0,1fr))">` +
        mons
          .map((mon) => {
            const spr = mon.monKey ? MON_IMG[mon.monKey] || BLANK_GIF : BLANK_GIF;
            const dataMonAttr = mon.monKey ? ` data-mon="${esc(mon.monKey)}"` : '';
            const shortLbl = abbreviateSpeedLabel(mon.name);
            return (
              `<span class="v2-heat-mon" title="${esc(mon.name)}">` +
              `<img class="ed-pixel-sprite ${heatSprCls} object-contain [image-rendering:pixelated]" src="${esc(spr)}"${dataMonAttr} alt="${esc(mon.name)}" width="${heatSprPx}" height="${heatSprPx}" loading="lazy" decoding="async">` +
              `<span class="v2-heat-mon-lbl">${esc(shortLbl)}</span>` +
              '</span>'
            );
          })
          .join('') +
        '</div>' +
        '<span aria-hidden="true"></span>' +
        '</div>'
      : '';

  const heatHtml =
    heatRows.length > 0
      ? heatRows
          .map((row) => {
            const segsHtml = row.segments
              .map((seg, si) => {
                const segTitle = row.segmentTitles[si] || '';
                if (seg === 'quad') {
                  return `<span class="v2-hseg is-quad" title="${esc(segTitle)}">4×</span>`;
                }
                if (seg === 'weak') {
                  return `<span class="v2-hseg is-weak t-bg-${esc(row.typeSlug)}" title="${esc(segTitle)}">2×</span>`;
                }
                if (seg === 'imm') {
                  return `<span class="v2-hseg is-imm" title="${esc(segTitle)}">0×</span>`;
                }
                return `<span class="v2-hseg is-neutral" title="${esc(segTitle)}"></span>`;
              })
              .join('');
            return (
              '<div class="v2-heat-row">' +
              `<i class="t-img t-bg-${esc(row.typeSlug)}" role="img" aria-label="${esc(row.typeName)}" title="${esc(row.typeName)}"></i>` +
              `<div class="v2-heat-segs" style="grid-template-columns:repeat(${Math.max(1, row.total)},minmax(0,1fr))">${segsHtml}</div>` +
              `<span class="v2-heat-val">${row.count}/${row.total}</span>` +
              '</div>'
            );
          })
          .join('')
      : '<div class="v2-heat-empty">Balanced defensive profile across this roster.</div>';

  return (
    '<div class="v2-scout-top">' +
    '<div class="v2-scout-hdr">' +
    '<span class="v2-scout-kicker">SHARED WEAKNESSES</span>' +
    `<span class="${stampCls}">${esc(capText)}</span>` +
    '</div>' +
    `<div class="v2-heat-matrix">${monColsHtml}<div class="v2-heat-rows">${heatHtml}</div></div>` +
    '</div>' +
    buildSpeedRulerHtml(mons)
  );
}

function renderMonMediaHtml(mon: V2RosterMon, bossSlug?: string): string {
  const spriteUrl = mon.monKey ? MON_IMG[mon.monKey] || BLANK_GIF : BLANK_GIF;
  if (mon.isAce) {
    const dexArt = mon.dexId > 0 ? DEX_EDITORIAL_ART[mon.dexId] : undefined;
    const bossArt = bossSlug ? BOSS_ACE_ART[bossSlug] : undefined;
    const aceArt = dexArt ?? (bossArt && bossArt.name.toLowerCase() === mon.name.toLowerCase() ? bossArt : undefined);
    if (aceArt) {
      const artUrl = getEditorialArtUrl(aceArt.slug);
      const fallbackAttr = mon.monKey ? ` data-mon-fallback="${esc(mon.monKey)}"` : '';
      return `<img src="${esc(artUrl)}" alt="${esc(mon.name)}" width="44" height="44" loading="lazy" decoding="async"${fallbackAttr}>`;
    }
  }
  const dataMonAttr = mon.monKey ? ` data-mon="${esc(mon.monKey)}"` : '';
  return `<img class="ed-pixel-sprite px" src="${esc(spriteUrl)}"${dataMonAttr} alt="${esc(mon.name)}" width="44" height="44" loading="lazy" decoding="async">`;
}

export interface V2LedgerSummaryOptions {
  readonly ctx?: EditorialHydrationContext | undefined;
  readonly capLv?: number | undefined;
  readonly diffLabel?: string | undefined;
  readonly formatLabel?: string | undefined;
  readonly hasLeftScout?: boolean | undefined;
}

function renderOffenseAndGearCellHtml(mons: ReadonlyArray<V2RosterMon>, opts?: V2LedgerSummaryOptions): string {
  let phy = 0;
  let spc = 0;
  let sta = 0;
  const moveTypeCounts = new Map<string, { readonly name: string; count: number }>();
  const seenItems = new Map<string, { readonly name: string; readonly key: string; count: number }>();
  const seenAbilities = new Map<string, { readonly name: string; readonly key: string; count: number }>();

  for (const mon of mons) {
    if (mon.item && mon.item !== 'None' && mon.item !== '-') {
      const k = mon.item.toLowerCase();
      const prev = seenItems.get(k);
      if (prev) {
        prev.count += 1;
      } else {
        seenItems.set(k, { name: mon.item, key: mon.itemKey, count: 1 });
      }
    }
    if (mon.ability && mon.ability !== '-') {
      const k = mon.ability.toLowerCase();
      const prev = seenAbilities.get(k);
      if (prev) {
        prev.count += 1;
      } else {
        seenAbilities.set(k, { name: mon.ability, key: mon.abilityKey, count: 1 });
      }
    }
    for (const mv of mon.moves) {
      if (mv.cat === 'PHY') {
        phy += 1;
      } else if (mv.cat === 'SPC') {
        spc += 1;
      } else if (mv.cat === 'STA') {
        sta += 1;
      }
      if (mv.cat !== 'STA' && mv.type) {
        const slug = normalizeTypeSlug(mv.type);
        const prev = moveTypeCounts.get(slug);
        if (prev) {
          prev.count += 1;
        } else {
          moveTypeCounts.set(slug, { name: mv.type, count: 1 });
        }
      }
    }
  }

  const totalMoves = Math.max(1, phy + spc + sta);
  const phyPct = Math.round((phy / totalMoves) * 100);
  const spcPct = Math.round((spc / totalMoves) * 100);
  const staPct = Math.max(0, 100 - phyPct - spcPct);

  const topCoverage = [...moveTypeCounts.entries()].sort((a, b) => b[1].count - a[1].count).slice(0, 6);
  const covHtml =
    topCoverage.length > 0
      ? topCoverage
          .map(
            ([slug, info]) =>
              `<span class="v2-rs-cov-chip"><i class="t-img t-bg-${esc(slug)}" role="img" aria-label="${esc(info.name)}" title="${esc(info.name)}"></i><span class="v2-rs-cov-cnt">×${info.count}</span></span>`,
          )
          .join('')
      : '<span class="v2-rs-sub">Standard coverage</span>';

  const gearChips: Array<string> = [];
  for (const it of [...seenItems.values()].slice(0, 4)) {
    const suffix = it.count > 1 ? ` ×${it.count}` : '';
    const attr = it.key ? ` data-item-link="${esc(it.key)}" role="button" tabindex="0"` : '';
    gearChips.push(
      `<span class="v2-rs-gear-chip is-item${it.key ? ' clk-inline cursor-pointer' : ''}"${attr}>${esc(it.name)}${suffix}</span>`,
    );
  }
  for (const ab of [...seenAbilities.values()].slice(0, Math.max(2, 6 - gearChips.length))) {
    const suffix = ab.count > 1 ? ` ×${ab.count}` : '';
    const attr = ab.key ? ` data-ab-link="${esc(ab.key)}" role="button" tabindex="0"` : '';
    gearChips.push(
      `<span class="v2-rs-gear-chip is-ab${ab.key ? ' clk-inline cursor-pointer' : ''}"${attr}>${esc(ab.name)}${suffix}</span>`,
    );
  }

  const isEasyDiff = opts?.diffLabel === 'EASY';
  const badgeText = isEasyDiff
    ? 'NO CAP'
    : opts?.capLv
      ? `CAP LV ${opts.capLv}`
      : opts?.formatLabel
        ? opts.formatLabel.toUpperCase()
        : `${mons.length} MONS`;

  return (
    '<aside class="v2-roster-summary-cell v2-mb-scout-cell v2-scout-card is-offense-profile" aria-label="Roster offense and gear profile">' +
    `<div class="v2-rs-hdr"><strong>OFFENSE &amp; GEAR</strong><span class="v2-rs-badge">${esc(badgeText)}</span></div>` +
    '<div class="v2-rs-prof-body">' +
    '<div class="v2-rs-prof-sec">' +
    '<div class="v2-rs-k">DAMAGE SPLIT</div>' +
    `<div class="v2-rs-split-bar" aria-hidden="true">` +
    (phy > 0 ? `<span class="is-phy" style="width:${phyPct}%"></span>` : '') +
    (spc > 0 ? `<span class="is-spc" style="width:${spcPct}%"></span>` : '') +
    (sta > 0 ? `<span class="is-sta" style="width:${staPct}%"></span>` : '') +
    '</div>' +
    '<div class="v2-rs-split-leg">' +
    `<span class="v2-rs-split-it"><i class="is-phy" aria-hidden="true"></i>PHY <b>${phy}</b></span>` +
    `<span class="v2-rs-split-it"><i class="is-spc" aria-hidden="true"></i>SPC <b>${spc}</b></span>` +
    `<span class="v2-rs-split-it"><i class="is-sta" aria-hidden="true"></i>STA <b>${sta}</b></span>` +
    '</div>' +
    '</div>' +
    '<div class="v2-rs-prof-sec">' +
    '<div class="v2-rs-k">INCOMING COVERAGE</div>' +
    `<div class="v2-rs-cov-grid">${covHtml}</div>` +
    '</div>' +
    (gearChips.length > 0
      ? '<div class="v2-rs-prof-sec">' +
        '<div class="v2-rs-k">ITEMS &amp; ABILITIES</div>' +
        `<div class="v2-rs-gear-grid">${gearChips.join('')}</div>` +
        '</div>'
      : '') +
    '</div>' +
    '</aside>'
  );
}

function renderRosterSummaryCellHtml(mons: ReadonlyArray<V2RosterMon>, opts?: V2LedgerSummaryOptions): string {
  if (opts?.hasLeftScout) {
    return renderOffenseAndGearCellHtml(mons, opts);
  }
  const types = opts?.ctx?.types.length ? opts.ctx.types : TYPES;
  const typeEff = opts?.ctx?.typeEff.length ? opts.ctx.typeEff : TYPE_EFF;
  const heatRows = computeV2WeaknessHeat(mons, types, typeEff);

  let fastestMon = mons[0];
  let maxSpe = fastestMon?.stats[5]?.value ?? 0;
  for (const mon of mons) {
    const spe = mon.stats[5]?.value ?? 0;
    if (spe > maxSpe) {
      maxSpe = spe;
      fastestMon = mon;
    }
  }

  const leadMon = mons.find((m) => m.isLead) ?? mons[0];
  const aceMon = mons.find((m) => m.isAce) ?? mons.at(-1);

  const pillsHtml =
    heatRows.length > 0
      ? heatRows
          .map((row) => {
            const pct = Math.max(8, Math.min(100, Math.round((row.count / Math.max(1, row.total)) * 100)));
            const monChips = row.weakNames
              .map((rawName) => {
                const isQuad = rawName.endsWith(' 4×');
                const baseName = isQuad ? rawName.slice(0, -3).trim() : rawName;
                return isQuad
                  ? `<span class="v2-rs-mon">${esc(baseName)} <em class="is-4x">4×</em></span>`
                  : `<span class="v2-rs-mon">${esc(baseName)}</span>`;
              })
              .join('');
            return (
              '<div class="v2-rs-wk-row">' +
              `<i class="t-img t-bg-${esc(row.typeSlug)}" role="img" aria-label="${esc(row.typeName)}" title="${esc(row.typeName)}"></i>` +
              `<div class="v2-rs-wk-mons">${monChips}</div>` +
              `<span class="v2-rs-ratio-wrap"><span class="v2-rs-bar" aria-hidden="true"><span class="v2-rs-bar-fill tp-${esc(row.typeSlug)}" style="width:${pct}%"></span></span><span class="v2-rs-ratio">${row.count}/${row.total}</span></span>` +
              '</div>'
            );
          })
          .join('')
      : '<span class="v2-rs-sub">Balanced defensive profile</span>';

  const speedMetricHtml =
    maxSpe > 0 && fastestMon
      ? `<div class="v2-rs-spe-line"><span class="v2-rs-spe-num">${maxSpe} SPE</span><span class="v2-rs-spe-mon">${esc(fastestMon.name)}</span></div>`
      : aceMon
        ? `<div class="v2-rs-spe-line"><span class="v2-rs-spe-num">Lv ${aceMon.lv}</span><span class="v2-rs-spe-mon">${esc(aceMon.name)}</span></div>`
        : '<div class="v2-rs-spe-line"><span class="v2-rs-spe-mon">Standard Speed Tier</span></div>';

  const leadBit = leadMon ? `${leadMon.name}${leadMon.ability ? ` (${leadMon.ability})` : ''}` : '';
  const aceExtra = [aceMon?.ability, aceMon?.item].filter(Boolean).join(' · ');
  const aceBit = aceMon && aceMon !== leadMon ? `${aceMon.name}${aceExtra ? ` (${aceExtra})` : ''}` : '';
  const roleLines: Array<string> = [];
  if (leadBit) {
    roleLines.push(
      `<div class="v2-rs-role-line"><span class="v2-rs-role-k">Lead</span> <span class="v2-rs-role-v" title="${esc(leadBit)}">${esc(leadBit)}</span></div>`,
    );
  }
  if (aceBit) {
    roleLines.push(
      `<div class="v2-rs-role-line"><span class="v2-rs-role-k">Ace</span> <span class="v2-rs-role-v" title="${esc(aceBit)}">${esc(aceBit)}</span></div>`,
    );
  } else if (!leadBit && aceMon) {
    roleLines.push(
      `<div class="v2-rs-role-line"><span class="v2-rs-role-k">Ace</span> <span class="v2-rs-role-v">${esc(aceMon.name)}</span></div>`,
    );
  }
  const matchupRolesHtml =
    roleLines.length > 0
      ? `<div class="v2-rs-roles">${roleLines.join('')}</div>`
      : '<div class="v2-rs-role-line"><span class="v2-rs-role-v">Full Roster</span></div>';

  const isEasyDiff = opts?.diffLabel === 'EASY';
  const topWeak = heatRows[0];
  const matchupSub =
    topWeak && topWeak.count >= 2
      ? `Target ${topWeak.typeName} (${topWeak.count}/${topWeak.total} weak)`
      : isEasyDiff
        ? 'No Level Cap · EASY'
        : opts?.capLv
          ? `Level Cap ${opts.capLv}${opts.diffLabel ? ` · ${opts.diffLabel}` : ''}`
          : `${mons.length} Pokémon encounter`;

  const badgeText = isEasyDiff
    ? 'NO CAP'
    : opts?.capLv
      ? `CAP LV ${opts.capLv}`
      : opts?.formatLabel
        ? opts.formatLabel.toUpperCase()
        : `${mons.length} MONS`;

  return (
    '<aside class="v2-roster-summary-cell v2-mb-scout-cell v2-scout-card" aria-label="Roster scouting summary">' +
    `<div class="v2-rs-hdr"><strong>SCOUTING SUMMARY</strong><span class="v2-rs-badge">${esc(badgeText)}</span></div>` +
    `<div class="v2-rs-wk-sec"><div class="v2-rs-k">PRIMARY WEAKNESSES</div><div class="v2-rs-pills">${pillsHtml}</div></div>` +
    '<div class="v2-rs-brief">' +
    '<div class="v2-rs-cell">' +
    '<div class="v2-rs-k">SPEED BENCHMARK</div>' +
    speedMetricHtml +
    `<div class="v2-rs-target-tag">${esc(matchupSub)}</div>` +
    '</div>' +
    '<div class="v2-rs-cell">' +
    '<div class="v2-rs-k">KEY MATCHUP</div>' +
    matchupRolesHtml +
    '</div>' +
    '</div>' +
    '</aside>'
  );
}

function renderMonWeaknessStripHtml(
  mon: V2RosterMon,
  typeIndexMap: ReadonlyMap<string, number>,
  mutableTypes: Array<string>,
  mutableEff: Array<Array<number>>,
): string {
  const indices: Array<number> = [];
  for (const tp of mon.types) {
    const idx = typeIndexMap.get(normalizeTypeSlug(tp));
    if (idx !== undefined) {
      indices.push(idx);
    }
  }
  if (indices.length === 0) {
    return '';
  }
  const def = computeMonDefense(indices, mon.ability, mutableTypes, mutableEff);
  const weakItems: Array<{ readonly ti: number; readonly mult: number }> = [];
  for (const ti of def.quadWeak) {
    weakItems.push({ ti, mult: 4 });
  }
  for (const ti of def.doubleWeak) {
    weakItems.push({ ti, mult: 2 });
  }
  if (weakItems.length === 0) {
    return '<div class="v2-mc-weak"><span class="v2-mc-wk-lbl">WEAK</span><span class="v2-mc-wk-none">None</span></div>';
  }
  const shown = weakItems.slice(0, 4);
  const pillsHtml = shown
    .map(({ ti, mult }) => {
      const tName = mutableTypes[ti] || 'Normal';
      const slug = normalizeTypeSlug(tName);
      if (mult >= 3.5) {
        return (
          `<span class="v2-mc-wk-item is-quad" title="4x weak to ${esc(tName)}">` +
          '<span class="v2-mc-wk-4x">4×</span>' +
          `<i class="t-img t-bg-${esc(slug)}" role="img" aria-label="${esc(tName)}"></i>` +
          '</span>'
        );
      }
      return `<i class="t-img t-bg-${esc(slug)}" role="img" aria-label="${esc(tName)}" title="2x weak to ${esc(tName)}"></i>`;
    })
    .join('');
  const extraCount = weakItems.length - shown.length;
  const moreHtml = extraCount > 0 ? `<span class="v2-mc-wk-more">+${extraCount}</span>` : '';
  return `<div class="v2-mc-weak"><span class="v2-mc-wk-lbl">WEAK</span><div class="v2-mc-wk-pills">${pillsHtml}${moreHtml}</div></div>`;
}

export function renderV2LedgerGridHtml(
  mons: ReadonlyArray<V2RosterMon>,
  bossSlug?: string,
  summaryOpts?: V2LedgerSummaryOptions,
): string {
  if (mons.length === 0) {
    return '<div class="v2-ledger-empty">Roster details unavailable.</div>';
  }

  const typesList = summaryOpts?.ctx?.types.length ? summaryOpts.ctx.types : TYPES;
  const typeEffList = summaryOpts?.ctx?.typeEff.length ? summaryOpts.ctx.typeEff : TYPE_EFF;
  const typeIndexMap = getEffectiveTypeIndexMap(typesList);
  const mutableTypes = [...typesList];
  const mutableEff = typeEffList.map((row) => [...row]);

  const cells = mons
    .map((mon) => {
      const roleBadges: Array<string> = [];
      if (mon.isLead) {
        roleBadges.push('<span class="v2-role is-lead">LEAD</span>');
      }
      if (mon.isAce) {
        roleBadges.push('<span class="v2-role is-ace">ACE</span>');
      }

      const typeTags = mon.types
        .map((tp) => {
          const slug = normalizeTypeSlug(tp);
          return `<i class="t-img t-bg-${esc(slug)}" role="img" aria-label="${esc(tp)}" title="${esc(tp)}"></i>`;
        })
        .join('');

      const hasMonClick = Boolean(mon.trMonKey || mon.dexId > 0);
      const hdrClickAttr = mon.trMonKey
        ? ` data-trmon="${esc(mon.trMonKey)}"`
        : mon.dexId > 0
          ? ` data-dex="${mon.dexId}"`
          : '';
      const hdrCls = hasMonClick ? 'v2-mc-hdr is-interactive cursor-pointer' : 'v2-mc-hdr';
      const mediaCls = hasMonClick ? 'v2-mc-media relative transition-colors' : 'v2-mc-media relative';

      const nameEl =
        mon.dexId > 0
          ? `<span role="button" tabindex="0" class="v2-mc-name cursor-pointer transition-colors" data-dex="${mon.dexId}" title="Open ${esc(mon.name)} Pokédex entry">${esc(mon.name)}</span>`
          : hasMonClick
            ? `<span class="v2-mc-name transition-colors">${esc(mon.name)}</span>`
            : `<span class="v2-mc-name">${esc(mon.name)}</span>`;

      const resolvedGender = mon.gender ?? (mon.trMonKey ? getTrainerMons()[mon.trMonKey]?.g : undefined);
      const genderBadgeHtml = formatGenderBadgeHtml(
        resolvedGender,
        'absolute bottom-[2px] right-[3px] text-[9px]! pointer-events-none',
      );

      const lvAttrs =
        mon.lvBase > 0 && mon.lvTid
          ? ` data-lv-b="${mon.lvBase}" data-lv-tid="${esc(mon.lvTid)}" data-lv-d="${mon.lvDelta}" data-lv-p="Lv "`
          : '';

      const lvTagHtml = `<span class="v2-lv-tag shrink-0 font-mono text-[10px] font-semibold text-muted-foreground tabular-nums"${lvAttrs}>Lv ${mon.lv}</span>`;

      const abValHtml = mon.ability
        ? mon.abilityKey
          ? `<span role="button" tabindex="0" class="clk-inline text-[11px] font-semibold [color:var(--body-ink)] truncate hover:text-milestone-fg hover:underline underline-offset-2 cursor-pointer transition-colors" data-ab-link="${esc(mon.abilityKey)}">${esc(mon.ability)}</span>`
          : `<span class="text-[11px] font-semibold [color:var(--body-ink)] truncate">${esc(mon.ability)}</span>`
        : '<span class="text-[11px] text-muted-foreground">-</span>';

      const abGroupHtml =
        '<div class="inline-flex items-center gap-1 min-w-0">' +
        '<span class="font-mono text-[8.5px] font-bold uppercase tracking-[0.08em] text-muted-foreground mr-0.5 shrink-0">ABILITY</span>' +
        abValHtml +
        '</div>';

      const itemGroupHtml = mon.item
        ? '<div class="inline-flex items-center gap-1 min-w-0 shrink-0 max-w-[52%]">' +
          '<span class="font-mono text-[8.5px] font-bold uppercase tracking-[0.08em] text-muted-foreground mr-0.5 shrink-0">ITEM</span>' +
          (mon.itemKey
            ? `<span role="button" tabindex="0" class="v2-mc-item clk-inline text-[11px] font-semibold truncate hover:text-milestone-fg hover:underline underline-offset-2 cursor-pointer transition-colors" data-item-link="${esc(mon.itemKey)}">${esc(mon.item)}</span>`
            : `<span class="v2-mc-item text-[11px] font-semibold truncate">${esc(mon.item)}</span>`) +
          '</div>'
        : '';

      let maxThreatStat = 0;
      for (let si = 1; si < 6; si++) {
        const sv = mon.stats[si]?.value ?? 0;
        if (sv > maxThreatStat) {
          maxThreatStat = sv;
        }
      }

      const statsHtml = STAT_SHORT_LABELS.map((lbl, idx) => {
        const entry = mon.stats[idx];
        const val = entry ? entry.value : 0;
        const mod = entry?.mod ?? '';
        const modCls = STAT_MOD_CLASS[mod];
        const isPeak = idx > 0 && maxThreatStat > 0 && val >= maxThreatStat;
        const peakCls = isPeak
          ? mod
            ? ' border-t-2 border-t-primary/70'
            : ' border-t-2 border-t-primary/70 bg-surface-elevated/60'
          : ' border-t-2 border-t-transparent';
        const statTitle = isPeak ? ` title="${lbl} ${val} (primary stat)"` : '';
        return `<div class="v2-st${modCls}${peakCls}"${statTitle}><span>${lbl}</span><strong>${val > 0 ? val : '-'}</strong></div>`;
      }).join('');

      const weakHtml = renderMonWeaknessStripHtml(mon, typeIndexMap, mutableTypes, mutableEff);

      const movesHtml = mon.moves
        .map((mv) => {
          const mvSlug = normalizeTypeSlug(mv.type);
          const stabCls = mv.stab ? ' stab' : '';
          const cat = resolveMoveCategory(mv, summaryOpts?.ctx);
          const catHtml = cat
            ? `<i class="cat-img cat-bg-${MOVE_CAT_INDEX[cat]}" role="img" aria-label="${MOVE_CAT_TITLE[cat]}" title="${MOVE_CAT_TITLE[cat]}"></i>`
            : '<span class="v2-mv-cat"></span>';
          const isStatusMove = cat === 'STA';
          const weightColorCls = isStatusMove
            ? 'font-medium text-muted-foreground'
            : mv.stab
              ? 'font-bold text-foreground'
              : 'font-medium text-foreground/90';
          const mvRowCls = mv.id
            ? 'v2-mv group/mv hover:bg-surface-elevated active:bg-secondary cursor-pointer rounded-[3px] transition-colors'
            : 'v2-mv';
          const mvRowAttrs = mv.id
            ? ` role="button" tabindex="0" data-move-link="${esc(mv.id)}" title="Open ${esc(mv.name)} move details (${esc(mv.type)})"`
            : '';
          const hoverTextCls = mv.id ? ' group-hover/mv:text-milestone-fg transition-colors' : '';
          const nameMarkup = `<span class="v2-mv-nm${stabCls} ${weightColorCls}${hoverTextCls}">${esc(mv.name)}</span>`;
          return (
            `<div class="${mvRowCls}"${mvRowAttrs}>` +
            `<span class="v2-mv-bar tp-${esc(mvSlug)}" title="${esc(mv.type)}"></span>` +
            nameMarkup +
            catHtml +
            `<span class="v2-mv-pw">${esc(formatMovePower(mv.power))}</span>` +
            '</div>'
          );
        })
        .join('');

      const trMonAttr = mon.trMonKey ? ` data-trmon="${esc(mon.trMonKey)}"` : '';
      const stTmkAttr = mon.trMonKey ? ` data-st-tmk="${esc(mon.trMonKey)}"` : '';

      return (
        `<article class="v2-mon-cell${mon.isAce ? ' is-ace' : ''}"${trMonAttr}>` +
        '<div class="v2-mc-grid">' +
        '<div class="v2-mc-left">' +
        `<div class="${hdrCls}"${hdrClickAttr}>` +
        `<div class="${mediaCls}">${renderMonMediaHtml(mon, bossSlug)}${genderBadgeHtml}</div>` +
        '<div class="v2-mc-id min-w-0">' +
        `<div class="v2-mc-name-row flex items-center gap-1.5 min-w-0">${nameEl}${lvTagHtml}${roleBadges.join('')}</div>` +
        `<div class="v2-mc-types">${typeTags}</div>` +
        '</div>' +
        '</div>' +
        `<div class="v2-mc-meta">${abGroupHtml}${itemGroupHtml}</div>` +
        `<div class="v2-mc-stats"${stTmkAttr}>${statsHtml}</div>` +
        weakHtml +
        '</div>' +
        '<div class="v2-mc-right-pane">' +
        '<div class="v2-mc-mv-hdr"><span>MOVESET</span><span>CAT · BP</span></div>' +
        `<div class="v2-mc-moves">${movesHtml}</div>` +
        '</div>' +
        '</div>' +
        '</article>'
      );
    })
    .join('');

  const summaryCellHtml =
    mons.length > 1 && mons.length % 2 === 1 ? renderRosterSummaryCellHtml(mons, summaryOpts) : '';

  return `<div class="v2-ledger-grid">${cells}${summaryCellHtml}</div>`;
}

export function upgradeTrackerActionPill(lbl: HTMLLabelElement, idle: string, done: string): void {
  const cb = lbl.querySelector<HTMLInputElement>('input.trk-cb[data-trk]');
  if (!cb) {
    return;
  }
  lbl.classList.remove('trk-cb-only', 'trk-pill-sm');
  lbl.classList.add('trk-pill-lbl', 'trk-action-pill');
  lbl.dataset['trkVerbIdle'] = idle;
  lbl.dataset['trkVerbDone'] = done;

  const isDone = cb.checked;
  lbl.classList.toggle('trk-done', isDone);
  let span = lbl.querySelector<HTMLElement>('.trk-pill-txt');
  if (!span) {
    span = lbl.ownerDocument.createElement('span');
    span.className = 'trk-pill-txt';
    lbl.append(span);
  }
  span.dataset['trkIdle'] = idle;
  span.dataset['trkDone'] = done;
  span.textContent = isDone ? done : idle;
  lbl.setAttribute('aria-label', isDone ? `${done}: click to unmark` : idle);
}

const PLAYBOOK_EMOJI_RE = /[\u{1F300}-\u{1FAFF}\u2600-\u27BF]\uFE0F?/gu;
const PLAYBOOK_LEAD_LABEL_RE =
  /^\s*<(?:b|strong)[^>]*>\s*(?:Battle\s+Profile|Before\s+You\s+Battle|Tactical\s+Gameplan|What\s+You(?:'|\u2019)ll\s+Need|Key\s+Picks|How\s+to\s+Win|Prep(?:aration)?)\s*:?\s*<\/(?:b|strong)>\s*/i;

function cleanPlaybookFragmentHtml(rawHtml: string | null | undefined): string {
  if (!rawHtml) {
    return '';
  }
  return rawHtml
    .replaceAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/gi, '')
    .replaceAll(PLAYBOOK_EMOJI_RE, '')
    .replace(PLAYBOOK_LEAD_LABEL_RE, '')
    .replace(/^\s*:\s*/, '')
    .replaceAll(/\s{2,}/g, ' ')
    .trim();
}

function extractCounterMoveChips(mvsEl: HTMLElement | null): Array<V2PlaybookCounterChip> {
  if (!mvsEl) {
    return [];
  }
  const chips: Array<V2PlaybookCounterChip> = [];
  const seen = new Set<string>();
  mvsEl.querySelectorAll<HTMLElement>('[data-move-link], [data-item-link], [data-ab-link]').forEach((el) => {
    const label = cleanInlineText(el.textContent);
    if (!label) {
      return;
    }
    let attrName: V2PlaybookCounterChip['attrName'] = '';
    let attrVal = '';
    if (el.dataset['moveLink']) {
      attrName = 'data-move-link';
      attrVal = el.dataset['moveLink'];
    } else if (el.dataset['itemLink']) {
      attrName = 'data-item-link';
      attrVal = el.dataset['itemLink'];
    } else if (el.dataset['abLink']) {
      attrName = 'data-ab-link';
      attrVal = el.dataset['abLink'];
    }
    const dedupeKey = `${attrName}:${attrVal}:${label.toLowerCase()}`;
    if (!seen.has(dedupeKey)) {
      seen.add(dedupeKey);
      chips.push({ label, attrName, attrVal });
    }
  });
  if (chips.length > 0) {
    return chips;
  }
  const plain = cleanInlineText(mvsEl.textContent).replaceAll(PLAYBOOK_EMOJI_RE, '').trim();
  if (!plain) {
    return [];
  }
  for (const part of plain.split(/\s*(?:,|·|\/)\s*/)) {
    const label = part.trim();
    if (label && !seen.has(label.toLowerCase())) {
      seen.add(label.toLowerCase());
      chips.push({ label, attrName: '', attrVal: '' });
    }
  }
  return chips;
}

function extractCounterCardsFromContainer(container: Element): Array<V2PlaybookCounterCard> {
  const counters: Array<V2PlaybookCounterCard> = [];
  const seen = new Set<string>();
  container.querySelectorAll<HTMLElement>('.sol-mon[data-dex]').forEach((monCard) => {
    const dexId = monCard.dataset['dex'] || '';
    const img = monCard.querySelector<HTMLImageElement>('img[data-mon]');
    const monKey = img?.dataset['mon'] || '';
    const abEl = monCard.querySelector<HTMLElement>('.sol-ab[data-ab-link]');
    const ability = cleanInlineText(abEl?.textContent).replaceAll(/[()]/g, '');
    const abilityKey = abEl?.dataset['abLink'] || '';
    const nameEl = monCard.querySelector('.sol-name');
    let monName = '';
    if (nameEl) {
      const clone = nameEl.cloneNode(true);
      if (isElement(clone)) {
        clone.querySelectorAll('.sol-ab').forEach((n) => {
          n.remove();
        });
        monName = cleanInlineText(clone.textContent)
          .replace(/[\s:·]+$/, '')
          .trim();
      }
    }
    const locationHtml = cleanPlaybookFragmentHtml(monCard.querySelector<HTMLElement>('.sol-src')?.innerHTML);
    const mvsEl = monCard.querySelector<HTMLElement>('.sol-mvs');
    const moveChips = extractCounterMoveChips(mvsEl);
    const movesHtml = cleanPlaybookFragmentHtml(mvsEl?.innerHTML);
    const roleHtml = cleanPlaybookFragmentHtml(monCard.querySelector<HTMLElement>('.sol-role')?.innerHTML);
    const key = `${dexId}:${monName.toLowerCase()}`;
    if (dexId && monName && !seen.has(key)) {
      seen.add(key);
      counters.push({
        dexId,
        monKey,
        name: monName,
        ability,
        abilityKey,
        locationHtml,
        moveChips,
        movesHtml,
        roleHtml,
      });
    }
  });
  return counters;
}

export function extractPlaybookPlans(solBox: HTMLElement | null): Array<V2PlaybookPlan> {
  if (!solBox) {
    return [];
  }
  const plans: Array<V2PlaybookPlan> = [];
  const prepParagraphs: Array<string> = [];
  solBox.querySelectorAll<HTMLElement>('.sol-prep').forEach((prepEl) => {
    const cleaned = cleanPlaybookFragmentHtml(prepEl.innerHTML);
    if (cleaned) {
      prepParagraphs.push(cleaned);
    }
  });
  const mergedPrepHtml = prepParagraphs.map((p) => `<p class="v2-pb-exec">${p}</p>`).join('');

  const planCards = solBox.querySelectorAll<HTMLElement>('.sol-plan-card');
  if (planCards.length > 0) {
    planCards.forEach((card, idx) => {
      const title = cleanInlineText(card.querySelector('.sol-plan-ttl')?.textContent) || `Battle Plan ${idx + 1}`;
      const numTag = cleanInlineText(card.querySelector('.sol-num')?.textContent) || `PLAN ${idx + 1}`;
      const needHtml = cleanPlaybookFragmentHtml(
        card.querySelector<HTMLElement>('.sol-need-box .sol-step-txt')?.innerHTML,
      );
      const execHtml = cleanPlaybookFragmentHtml(
        card.querySelector<HTMLElement>('.sol-exec-box .sol-step-txt')?.innerHTML,
      );
      const counters = extractCounterCardsFromContainer(card);

      const firstCounterSrc = cleanInlineText(card.querySelector('.sol-mon .sol-src')?.textContent);
      const tag =
        counters.length > 0
          ? `${counters.length} ${counters.length === 1 ? 'PICK' : 'PICKS'}`
          : firstCounterSrc && firstCounterSrc.length <= 24
            ? firstCounterSrc.toUpperCase()
            : numTag.toUpperCase();

      const sections: Array<V2PlaybookSection> = [];
      if (idx === 0 && mergedPrepHtml) {
        sections.push({ kicker: 'PREP', html: mergedPrepHtml });
      }
      if (needHtml) {
        sections.push({
          kicker: idx === 0 && mergedPrepHtml ? 'KEY PICKS' : 'PREP',
          html: `<p class="v2-pb-need">${needHtml}</p>`,
        });
      }
      if (execHtml) {
        sections.push({ kicker: 'GAMEPLAN', html: `<p class="v2-pb-exec">${execHtml}</p>` });
      }

      plans.push({
        title,
        tag,
        sections,
        counters,
      });
    });
    return plans;
  }

  const gimmickHtml = cleanPlaybookFragmentHtml(solBox.querySelector<HTMLElement>('.sol-gimmick')?.innerHTML);
  const gameplanHtml = cleanPlaybookFragmentHtml(solBox.querySelector<HTMLElement>('.sol-gameplan')?.innerHTML);
  const looseCounters = extractCounterCardsFromContainer(solBox);

  const unifiedSections: Array<V2PlaybookSection> = [];
  if (gimmickHtml) {
    unifiedSections.push({ kicker: 'PROFILE', html: `<p class="v2-pb-exec">${gimmickHtml}</p>` });
  }
  if (mergedPrepHtml) {
    unifiedSections.push({ kicker: 'PREP', html: mergedPrepHtml });
  }
  if (gameplanHtml) {
    unifiedSections.push({ kicker: 'GAMEPLAN', html: `<p class="v2-pb-exec">${gameplanHtml}</p>` });
  }

  if (unifiedSections.length > 0 || looseCounters.length > 0) {
    plans.push({
      title: gimmickHtml ? 'Battle Profile & Gameplan' : 'Tactical Gameplan & Counterplay',
      tag:
        looseCounters.length > 0
          ? `${looseCounters.length} ${looseCounters.length === 1 ? 'PICK' : 'PICKS'}`
          : 'PLAYBOOK',
      sections: unifiedSections,
      counters: looseCounters,
    });
    return plans;
  }

  const rawHtml = cleanPlaybookFragmentHtml(solBox.innerHTML);
  if (rawHtml) {
    plans.push({
      title: 'Battle Strategy',
      tag: 'PLAYBOOK',
      sections: [{ kicker: 'GAMEPLAN', html: rawHtml }],
      counters: [],
    });
  }
  return plans;
}

function parseCapsFromPrepText(text: string): { readonly normal: number; readonly challenge: number } {
  const normMatch = /Normal\s+cap\s+(\d+)/i.exec(text);
  const chalMatch = /Challenge\s+cap\s+(\d+)/i.exec(text);
  return {
    normal: normMatch?.[1] ? Number.parseInt(normMatch[1], 10) : 0,
    challenge: chalMatch?.[1] ? Number.parseInt(chalMatch[1], 10) : 0,
  };
}

function maxRosterLevel(mons: ReadonlyArray<V2RosterMon>): number {
  let maxLv = 0;
  for (const m of mons) {
    if (m.lv > maxLv) {
      maxLv = m.lv;
    }
  }
  return maxLv;
}

function extractBossSpreadData(spread: HTMLElement): ExtractedBossSpread {
  const bossId = spread.id || 'boss';
  const bossSlug = bossId.startsWith('boss-') ? bossId.slice(5) : '';

  const name =
    cleanInlineText(spread.querySelector('.mp-hero h2, .mp-hero h3, .mp-title, .stk-ttl-txt')?.textContent) ||
    (bossSlug ? bossSlug.charAt(0).toUpperCase() + bossSlug.slice(1) : 'Boss');
  const subtitle = cleanInlineText(spread.querySelector('.mp-sub, .mp-epithet')?.textContent);
  const location = cleanInlineText(spread.querySelector('.mp-loc, .mp-badge-loc, .mp-meta-line')?.textContent);
  const rawKicker =
    cleanInlineText(spread.querySelector('.mp-badge-kicker, .mp-kicker, .mp-pill-reg')?.textContent) || 'BOSS';
  const badgeName = cleanInlineText(spread.querySelector('.mp-badge-nm, .mp-badge-name')?.textContent);

  const pedTypeIcon = spread.querySelector('.mp-ped-types i');
  const resolvedAccent = spread.dataset['gymAccent'] || resolveBossGymAccent(bossSlug || name) || 'electric';
  const typeLabel = pedTypeIcon
    ? extractTypeNameFromIcon(pedTypeIcon)
    : resolvedAccent.charAt(0).toUpperCase() + resolvedAccent.slice(1);
  const trainerSlug = resolveTrainerArtSlug(bossSlug || name);

  const pedestal = spread.querySelector<HTMLElement>('.mp-pedestal[data-trainer-link]');
  const normalBlock = spread.querySelector<HTMLElement>('.diff-normal .mode-block, .mode-block');
  const chalBlock = spread.querySelector<HTMLElement>('.diff-challenge .mode-block');
  const easyBlock = spread.querySelector<HTMLElement>('.diff-easy-only .mode-block');

  const primaryTid =
    pedestal?.dataset['trainerLink'] ||
    normalBlock?.querySelector<HTMLElement>('.mode-hdr[data-trainer-link]')?.dataset['trainerLink'] ||
    '';
  const chalTid =
    pedestal?.dataset['trChal'] ||
    chalBlock?.querySelector<HTMLElement>('.mode-hdr[data-trainer-link]')?.dataset['trainerLink'] ||
    primaryTid;
  const easyTid =
    easyBlock?.querySelector<HTMLElement>('.mode-hdr[data-trainer-link]')?.dataset['trainerLink'] || primaryTid;

  const normalMons = normalBlock ? parseMonCardsFromDom(normalBlock) : [];
  const chalMons = chalBlock ? parseMonCardsFromDom(chalBlock) : normalMons;
  const easyMons = easyBlock ? parseMonCardsFromDom(easyBlock) : normalMons;

  const capText = cleanInlineText(spread.querySelector('.mp-stat-cap .mp-stat-val, .mp-cap-v')?.textContent);
  const baseCap = parseLeadingInt(capText) || maxRosterLevel(normalMons);
  const solBox = spread.querySelector<HTMLElement>('.sol-box');
  const prepCaps = parseCapsFromPrepText(cleanInlineText(solBox?.querySelector('.sol-prep')?.textContent));
  const normalCap = prepCaps.normal || baseCap || maxRosterLevel(normalMons);
  const challengeCap = prepCaps.challenge || maxRosterLevel(chalMons) || normalCap;
  const easyCap = maxRosterLevel(easyMons) || Math.max(1, normalCap - 2);

  const rewardEl = spread.querySelector<HTMLElement>('.mp-stat-rew .mp-stat-val, .mp-rew-v');
  const rawRewardHtml = rewardEl?.innerHTML.trim() || '';
  const rewardHtml =
    rawRewardHtml
      .replaceAll(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF]\uFE0F?\s*/gu, '')
      .replaceAll(/\s{2,}/g, ' ')
      .trim() || 'Badge &amp; Progression Unlock';
  const quote = stripSurroundingQuotes(cleanInlineText(spread.querySelector('.mp-quote')?.textContent));

  const dossierCards = spread.querySelectorAll<HTMLElement>('.mp-dossier-card');
  const storyDeckHtml =
    dossierCards[0]?.querySelector<HTMLElement>('.mp-d-text')?.innerHTML.trim() ||
    (subtitle ? esc(subtitle) : `Tactical breakdown for ${esc(name)}.`);
  const arenaCardText = dossierCards[1]?.querySelector<HTMLElement>('.mp-d-text')?.innerHTML.trim() || '';
  const gimmickLine = dossierCards[1]?.querySelector<HTMLElement>('.mp-gimmick-line')?.innerHTML.trim() || '';
  const briefBox = spread.querySelector<HTMLElement>('.brief-box');
  const briefText = briefBox
    ? cleanInlineText(briefBox.textContent).replace(/^In-Game Gym Guide Briefing:\s*/i, '')
    : '';
  const storyExtraHtml = gimmickLine || '';
  const arenaBriefHtml = briefText ? esc(briefText) : arenaCardText || `Prepare for ${esc(typeLabel)}-type pressure.`;

  const dossierGrid = spread.querySelector<HTMLElement>('.mp-dossier-grid');
  const dossierCells: Array<string> = [];
  if (dossierGrid) {
    dossierGrid.querySelectorAll<HTMLElement>('.mp-dossier-card').forEach((dCard, idx) => {
      const rawHdr = cleanPlaybookFragmentHtml(dCard.querySelector<HTMLElement>('.mp-d-hdr')?.innerHTML);
      const kickerText =
        cleanInlineText(rawHdr.replaceAll(/<[^>]+>/g, ' ')) || (idx === 0 ? 'TRAINER DOSSIER' : 'ARENA PROFILE');
      const bodyParagraphs: Array<string> = [];
      dCard.querySelectorAll<HTMLElement>('.mp-d-text').forEach((pEl) => {
        const cleaned = cleanPlaybookFragmentHtml(pEl.innerHTML);
        if (cleaned) {
          bodyParagraphs.push(`<p class="m-0 text-[12px] leading-[1.58] text-[var(--body-ink)]">${cleaned}</p>`);
        }
      });
      const notesHtml: Array<string> = [];
      const cardGimmick = cleanPlaybookFragmentHtml(dCard.querySelector<HTMLElement>('.mp-gimmick-line')?.innerHTML);
      if (cardGimmick) {
        notesHtml.push(
          `<div class="border-l-2 [border-left-color:var(--gym,_var(--primary))] pl-2.5 text-[11.5px] leading-[1.48] text-foreground">${cardGimmick}</div>`,
        );
      }
      const cardMega = cleanPlaybookFragmentHtml(dCard.querySelector<HTMLElement>('.mp-mega-strip')?.innerHTML);
      if (cardMega) {
        notesHtml.push(
          `<div class="border-l-2 border-l-amber-400 pl-2.5 text-[11.5px] font-semibold leading-[1.48] text-milestone-fg">${cardMega}</div>`,
        );
      }
      const cardDiff = cleanPlaybookFragmentHtml(dCard.querySelector<HTMLElement>('.mp-diff-strip')?.innerHTML);
      if (cardDiff) {
        notesHtml.push(
          `<div class="mt-auto border-t border-border pt-2 font-mono text-[10.5px] leading-[1.5] text-muted-foreground">${cardDiff}</div>`,
        );
      }
      if (bodyParagraphs.length > 0 || notesHtml.length > 0) {
        dossierCells.push(
          '<div class="bg-card p-4 flex flex-col gap-2.5 min-w-0 rounded-none border-0">' +
            `<div class="font-mono text-[9px] font-bold tracking-[0.14em] uppercase text-milestone-fg leading-none">${esc(kickerText)}</div>` +
            bodyParagraphs.join('') +
            notesHtml.join('') +
            '</div>',
        );
      }
    });
  }
  const briefCleanHtml = briefBox
    ? cleanPlaybookFragmentHtml(briefBox.innerHTML).replace(
        /^<(?:b|strong)[^>]*>In-Game Gym Guide Briefing:?\s*<\/(?:b|strong)>\s*/i,
        '',
      )
    : '';
  const dossierFullParts: Array<string> = [];
  if (dossierCells.length > 0) {
    const colCls = dossierCells.length === 1 ? 'grid-cols-1' : 'grid-cols-1 md:grid-cols-2';
    dossierFullParts.push(
      `<div class="v2-dossier-grid grid ${colCls} gap-px bg-[var(--border)]">${dossierCells.join('')}</div>`,
    );
  }
  if (briefCleanHtml) {
    dossierFullParts.push(
      '<div class="border-t border-border bg-background px-4 py-3 flex flex-col gap-1.5">' +
        '<div class="font-mono text-[9px] font-bold tracking-[0.14em] uppercase text-milestone-fg leading-none">IN-GAME GYM GUIDE BRIEFING</div>' +
        `<p class="m-0 text-[12px] leading-[1.56] text-[var(--body-ink)]">${briefCleanHtml}</p>` +
        '</div>',
    );
  }
  const dossierFullHtml = dossierFullParts.join('');

  const plans = extractPlaybookPlans(solBox);

  const domRosters: Record<Difficulty, ReadonlyArray<V2RosterMon>> = {
    easy: easyMons,
    normal: normalMons,
    challenge: chalMons,
  };

  return {
    bossId,
    bossSlug,
    name,
    subtitle,
    location,
    kicker: rawKicker,
    badgeName,
    typeLabel,
    gymAccent: resolvedAccent,
    trainerSlug,
    primaryTid,
    chalTid,
    easyTid,
    normalCap,
    challengeCap,
    easyCap,
    rewardHtml,
    quote,
    storyDeckHtml,
    storyExtraHtml,
    arenaBriefHtml,
    dossierFullHtml,
    plans,
    domRosters,
    hydratedRosters: { ...domRosters },
    lastHydratedReady: false,
  };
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

function getCapForDiff(data: ExtractedBossSpread, diff: Difficulty): number {
  if (diff === 'challenge') {
    return data.challengeCap || maxRosterLevel(data.hydratedRosters.challenge);
  }
  if (diff === 'easy') {
    return data.easyCap || maxRosterLevel(data.hydratedRosters.easy);
  }
  return data.normalCap || maxRosterLevel(data.hydratedRosters.normal);
}

function getTidForDiff(data: ExtractedBossSpread, diff: Difficulty): string {
  if (diff === 'challenge') {
    return data.chalTid || data.primaryTid;
  }
  if (diff === 'easy') {
    return data.easyTid || data.primaryTid;
  }
  return data.primaryTid;
}

function hydrateRostersIfReady(data: ExtractedBossSpread, ctx?: EditorialHydrationContext): void {
  if (!ctx?.dataReady) {
    return;
  }
  data.hydratedRosters = {
    easy: resolveRosterFromContext(data.easyTid, 'easy', ctx, data.domRosters.easy),
    normal: resolveRosterFromContext(data.primaryTid, 'normal', ctx, data.domRosters.normal),
    challenge: resolveRosterFromContext(data.chalTid, 'challenge', ctx, data.domRosters.challenge),
  };
  data.lastHydratedReady = true;
}

function buildBleedEcho(data: ExtractedBossSpread): string {
  const badgeWord = data.badgeName
    .replace(/\s+Badge$/i, '')
    .trim()
    .toUpperCase();
  const numMatch = /#\s*(\d+)|№\s*(\d+)/.exec(data.kicker);
  const numStr = (numMatch?.[1] || numMatch?.[2] || '').padStart(2, '0');
  if (badgeWord && numStr && numStr !== '00') {
    return `${badgeWord} · ${numStr}`;
  }
  if (badgeWord) {
    return badgeWord;
  }
  return data.typeLabel.toUpperCase();
}

function resolveCounterMoveTypeSlug(chip: V2PlaybookCounterChip, ctx?: EditorialHydrationContext): string | null {
  if (chip.attrName !== 'data-move-link' || !chip.attrVal) {
    return null;
  }
  const mvId = Number.parseInt(chip.attrVal, 10);
  const row =
    (Number.isFinite(mvId) ? lookupMoveRow(ctx?.movesDb, mvId) : undefined) ??
    MOVES[chip.attrVal] ??
    (Number.isFinite(mvId) ? MOVES[String(mvId)] : undefined);
  if (!row) {
    return null;
  }
  const typesList = ctx?.types.length ? ctx.types : TYPES;
  const typeName = typesList[Number(row[1])];
  return typeName ? normalizeTypeSlug(typeName) : null;
}

function renderCounterCardHtml(counter: V2PlaybookCounterCard, ctx?: EditorialHydrationContext): string {
  const spr = counter.monKey ? MON_IMG[counter.monKey] || BLANK_GIF : BLANK_GIF;
  const dataMonAttr = counter.monKey ? ` data-mon="${esc(counter.monKey)}"` : '';
  const abilityHtml = counter.ability
    ? counter.abilityKey
      ? `<span class="v2-cc-ab cursor-pointer" role="button" tabindex="0" data-ab-link="${esc(counter.abilityKey)}">${esc(counter.ability)}</span>`
      : `<span class="v2-cc-ab">${esc(counter.ability)}</span>`
    : '';
  const locHtml = counter.locationHtml ? `<span class="v2-cc-loc v2-clean-prose">${counter.locationHtml}</span>` : '';
  const metaParts: Array<string> = [];
  if (abilityHtml) {
    metaParts.push(abilityHtml);
  }
  if (locHtml) {
    metaParts.push(locHtml);
  }
  const metaRowHtml =
    metaParts.length > 0
      ? `<div class="v2-cc-meta">${metaParts.join('<span class="v2-cc-sep" aria-hidden="true">·</span>')}</div>`
      : '';
  const moveChipsHtml =
    counter.moveChips.length > 0
      ? '<div class="v2-cc-moves">' +
        counter.moveChips
          .map((chip) => {
            const attr = chip.attrName && chip.attrVal ? ` ${chip.attrName}="${esc(chip.attrVal)}"` : '';
            const roleAttr = attr ? ' role="button" tabindex="0"' : '';
            const interactiveCls = attr ? ' cursor-pointer' : '';
            const typeSlug = resolveCounterMoveTypeSlug(chip, ctx);
            const barCls = typeSlug ? `v2-cc-mv-bar tp-${esc(typeSlug)}` : 'v2-cc-mv-bar';
            const mvIdAttr =
              chip.attrName === 'data-move-link' && chip.attrVal ? ` data-mv-id="${esc(chip.attrVal)}"` : '';
            return (
              `<span class="v2-cc-mv${interactiveCls}"${roleAttr}${attr}>` +
              `<span class="${barCls}"${mvIdAttr} aria-hidden="true"></span>` +
              `<span class="v2-cc-mv-lbl">${esc(chip.label)}</span>` +
              '</span>'
            );
          })
          .join('') +
        '</div>'
      : counter.movesHtml
        ? `<div class="v2-cc-moves v2-clean-prose">${counter.movesHtml}</div>`
        : '';
  const roleHtml = counter.roleHtml ? `<p class="v2-cc-role v2-clean-prose">${counter.roleHtml}</p>` : '';

  return (
    '<article class="v2-counter-card">' +
    '<div class="v2-cc-top">' +
    `<button type="button" class="v2-cc-spr-btn" data-dex="${esc(counter.dexId)}" title="Open ${esc(counter.name)} Pokédex entry">` +
    `<img class="ed-pixel-sprite v2-cc-spr" src="${esc(spr)}"${dataMonAttr} alt="${esc(counter.name)}" width="36" height="36" loading="lazy" decoding="async">` +
    '</button>' +
    '<div class="v2-cc-id">' +
    `<button type="button" class="v2-cc-mon" data-dex="${esc(counter.dexId)}" title="Open ${esc(counter.name)} Pokédex entry">` +
    `<strong class="v2-cc-name">${esc(counter.name)}</strong>` +
    '</button>' +
    metaRowHtml +
    '</div>' +
    '</div>' +
    moveChipsHtml +
    roleHtml +
    '</article>'
  );
}

const playbookStageAnimCleanup = new WeakMap<HTMLElement, () => void>();

export function activateEditorialPlaybookTab(btn: HTMLElement): boolean {
  const playbook = btn.closest<HTMLElement>('.v2-pb-fullband, .ed-playbook');
  if (!playbook) {
    return false;
  }
  const tabKey = btn.dataset['edPbTab'] || '';
  if (!tabKey) {
    return false;
  }
  const prevTab = playbook.dataset['edPbActiveTab'] || '';
  const tabChanged = prevTab !== tabKey;
  const stage = playbook.querySelector<HTMLElement>('[data-ed-pb-stage]');
  const prefersReducedMotion =
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const shouldAnimate = Boolean(stage && tabChanged && !prefersReducedMotion);

  let fromH = 0;
  if (stage) {
    const existingCleanup = playbookStageAnimCleanup.get(stage);
    if (existingCleanup) {
      fromH = stage.getBoundingClientRect().height;
      existingCleanup();
    } else if (shouldAnimate) {
      fromH = stage.getBoundingClientRect().height;
    }
  }

  playbook.dataset['edPbActiveTab'] = tabKey;
  playbook.querySelectorAll<HTMLElement>('[data-ed-pb-tab]').forEach((tabBtn) => {
    const isActive = tabBtn.dataset['edPbTab'] === tabKey;
    tabBtn.classList.toggle('active', isActive);
    tabBtn.setAttribute('aria-selected', isActive ? 'true' : 'false');
    tabBtn.dataset['active'] = isActive ? 'true' : 'false';
  });

  let activePane: HTMLElement | null = null;
  for (const pane of playbook.querySelectorAll<HTMLElement>('[data-ed-pb-pane]')) {
    const isActive = pane.dataset['edPbPane'] === tabKey;
    pane.hidden = !isActive;
    pane.dataset['active'] = isActive ? 'true' : 'false';
    pane.classList.toggle('active', isActive);
    pane.classList.toggle('hidden', !isActive);
    pane.style.display = isActive ? '' : 'none';
    if (isActive) {
      activePane = pane;
    }
  }

  const metaEl = playbook.querySelector<HTMLElement>('.v2-pb-meta[data-pb-plans-label]');
  if (metaEl) {
    metaEl.textContent = tabKey === 'dossier' ? 'DOSSIER & LORE' : metaEl.dataset['pbPlansLabel'] || '';
  }

  if (shouldAnimate && stage) {
    const toH = stage.scrollHeight;
    const fadePane = activePane;
    if (fromH > 0 && toH > 0 && Math.abs(fromH - toH) > 2) {
      stage.style.overflow = 'hidden';
      stage.style.transition = 'none';
      stage.style.height = `${fromH}px`;
      if (fadePane) {
        fadePane.style.transition = 'none';
        fadePane.style.opacity = '0';
      }

      void stage.offsetHeight;

      stage.style.transition = 'height 240ms cubic-bezier(0.22, 1, 0.36, 1)';
      stage.style.height = `${toH}px`;
      if (fadePane) {
        fadePane.style.transition = 'opacity 180ms ease-out';
        fadePane.style.opacity = '1';
      }

      let done = false;
      let timerId: ReturnType<typeof setTimeout> | undefined;
      const cleanup = (): void => {
        if (done) {
          return;
        }
        done = true;
        if (timerId !== undefined) {
          clearTimeout(timerId);
          timerId = undefined;
        }
        stage.removeEventListener('transitionend', onTransitionEnd);
        stage.style.removeProperty('height');
        stage.style.removeProperty('overflow');
        stage.style.removeProperty('transition');
        if (fadePane) {
          fadePane.style.removeProperty('opacity');
          fadePane.style.removeProperty('transition');
        }
        if (playbookStageAnimCleanup.get(stage) === cleanup) {
          playbookStageAnimCleanup.delete(stage);
        }
      };
      const onTransitionEnd = (ev: TransitionEvent): void => {
        if (ev.target === stage && ev.propertyName === 'height') {
          cleanup();
        }
      };
      stage.addEventListener('transitionend', onTransitionEnd);
      timerId = setTimeout(cleanup, 320);
      playbookStageAnimCleanup.set(stage, cleanup);
    } else if (fadePane) {
      fadePane.style.transition = 'none';
      fadePane.style.opacity = '0';
      void fadePane.offsetHeight;
      fadePane.style.transition = 'opacity 180ms ease-out';
      fadePane.style.opacity = '1';

      let done = false;
      let timerId: ReturnType<typeof setTimeout> | undefined;
      const cleanup = (): void => {
        if (done) {
          return;
        }
        done = true;
        if (timerId !== undefined) {
          clearTimeout(timerId);
          timerId = undefined;
        }
        fadePane.style.removeProperty('opacity');
        fadePane.style.removeProperty('transition');
        if (playbookStageAnimCleanup.get(stage) === cleanup) {
          playbookStageAnimCleanup.delete(stage);
        }
      };
      timerId = setTimeout(cleanup, 220);
      playbookStageAnimCleanup.set(stage, cleanup);
    }
  }

  return true;
}

export function setPlaybookPlanExpanded(plan: HTMLElement, isOpen: boolean): void {
  plan.dataset['open'] = isOpen ? 'true' : 'false';
  const trigger = plan.querySelector<HTMLElement>(':scope > [data-v2-pb-toggle]');
  if (trigger) {
    trigger.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
  }
  const panel = plan.querySelector<HTMLElement>(':scope > .v2-pb-panel');
  if (panel) {
    panel.setAttribute('aria-hidden', isOpen ? 'false' : 'true');
    panel.inert = !isOpen;
  }
}

export function toggleEditorialPlaybookPlan(trigger: HTMLElement): boolean {
  const plan = trigger.closest<HTMLElement>('.v2-pb-plan');
  if (!plan) {
    return false;
  }
  const nextOpen = plan.dataset['open'] !== 'true';
  if (nextOpen) {
    const group = plan.dataset['v2PbGroup'];
    const scope = plan.closest<HTMLElement>('.v2-playbook') ?? plan.parentElement;
    if (group && scope) {
      scope.querySelectorAll<HTMLElement>('.v2-pb-plan[data-open="true"]').forEach((other) => {
        if (other !== plan && other.dataset['v2PbGroup'] === group) {
          setPlaybookPlanExpanded(other, false);
        }
      });
    }
  }
  setPlaybookPlanExpanded(plan, nextOpen);
  return true;
}

function renderPlaybookPlansListHtml(
  plans: ReadonlyArray<V2PlaybookPlan>,
  groupId: string,
  openFirst = false,
  ctx?: EditorialHydrationContext,
): string {
  return plans
    .map((plan, idx) => {
      const pNum = String(idx + 1).padStart(2, '0');
      const sectionsHtml = plan.sections
        .map(
          (sec) =>
            '<div class="v2-pb-sec">' +
            `<div class="v2-pb-kicker">${esc(sec.kicker)}</div>` +
            `<div class="v2-pb-copy v2-clean-prose">${sec.html}</div>` +
            '</div>',
        )
        .join('');

      const countersHtml =
        plan.counters.length > 0
          ? '<div class="v2-pb-sec">' +
            '<div class="v2-pb-kicker">COUNTERPLAY PICKS</div>' +
            `<div class="v2-counter-grid">${plan.counters.map((c) => renderCounterCardHtml(c, ctx)).join('')}</div>` +
            '</div>'
          : '';

      const isOpen = openFirst && idx === 0;
      const openStr = isOpen ? 'true' : 'false';
      const inertAttr = isOpen ? '' : ' inert';

      return (
        `<div class="v2-pb-plan" data-v2-pb-group="pb-${esc(groupId)}" data-open="${openStr}">` +
        `<button type="button" class="v2-pb-trigger" data-v2-pb-toggle="1" aria-expanded="${openStr}">` +
        `<span class="v2-pb-sum-l"><span class="v2-pnum">${pNum}</span><span class="v2-pttl">${esc(plan.title)}</span></span>` +
        `<span class="v2-ptag">${esc(plan.tag)}</span>` +
        '</button>' +
        `<div class="v2-pb-panel" aria-hidden="${isOpen ? 'false' : 'true'}"${inertAttr}>` +
        '<div class="v2-pb-panel-inner">' +
        `<div class="v2-pb-body v2-clean-prose">${sectionsHtml}${countersHtml}</div>` +
        '</div>' +
        '</div>' +
        '</div>'
      );
    })
    .join('');
}

export function renderV2StandalonePlaybookHtml(
  plans: ReadonlyArray<V2PlaybookPlan>,
  groupId: string,
  headingLabel = 'STRATEGY PLAYBOOK',
  openFirst = false,
  ctx?: EditorialHydrationContext,
): string {
  if (plans.length === 0) {
    return '';
  }
  const planCountLabel = `${plans.length} ${plans.length === 1 ? 'PLAN' : 'PLANS'} · ACCORDION`;
  return (
    '<div class="v2-pb-fullband v2-playbook v2-playbook-standalone">' +
    `<div class="v2-pb-head"><span>${esc(headingLabel)}</span><span class="v2-pb-meta">${esc(planCountLabel)}</span></div>` +
    renderPlaybookPlansListHtml(plans, groupId, openFirst, ctx) +
    '</div>'
  );
}

function renderPlaybookHtml(data: ExtractedBossSpread, ctx?: EditorialHydrationContext): string {
  const hasPlans = data.plans.length > 0;
  const hasDossier = Boolean(data.dossierFullHtml);
  if (!hasPlans && !hasDossier) {
    return '';
  }
  const defaultTab: 'strategy' | 'dossier' = hasPlans ? 'strategy' : 'dossier';
  const planCountLabel = `${data.plans.length} ${data.plans.length === 1 ? 'PLAN' : 'PLANS'} · ACCORDION`;
  const plansHtml = hasPlans ? renderPlaybookPlansListHtml(data.plans, data.bossId, false, ctx) : '';

  const tabsHtml =
    hasPlans && hasDossier
      ? '<div class="v2-pb-tabs" role="tablist" aria-label="Boss Strategy Playbook">' +
        `<button type="button" class="v2-pb-tab${defaultTab === 'strategy' ? ' active' : ''}" role="tab" aria-selected="${defaultTab === 'strategy'}" data-active="${defaultTab === 'strategy'}" data-ed-pb-tab="strategy">Strategy Playbook</button>` +
        `<button type="button" class="v2-pb-tab${defaultTab === 'dossier' ? ' active' : ''}" role="tab" aria-selected="${defaultTab === 'dossier'}" data-active="${defaultTab === 'dossier'}" data-ed-pb-tab="dossier">Dossier &amp; Lore</button>` +
        '</div>'
      : hasPlans
        ? '<span>STRATEGY PLAYBOOK</span>'
        : '<span>DOSSIER &amp; LORE</span>';

  const strategyPaneHtml = hasPlans
    ? `<div class="v2-pb-pane${defaultTab === 'strategy' ? ' active' : ' hidden'}" data-ed-pb-pane="strategy" data-active="${defaultTab === 'strategy'}"${defaultTab === 'strategy' ? '' : ' hidden style="display:none"'}>${plansHtml}</div>`
    : '';

  const dossierPaneHtml = hasDossier
    ? `<div class="v2-pb-pane v2-pb-dossier v2-clean-prose p-0 gap-0${defaultTab === 'dossier' ? ' active' : ' hidden'}" data-ed-pb-pane="dossier" data-active="${defaultTab === 'dossier'}"${defaultTab === 'dossier' ? '' : ' hidden style="display:none"'}>${data.dossierFullHtml}</div>`
    : '';

  const metaInitial = defaultTab === 'dossier' ? 'DOSSIER & LORE' : planCountLabel;

  return (
    `<div class="v2-pb-fullband v2-playbook ed-playbook rounded-none border-x-0 border-b-0" data-ed-boss-panel="playbook" data-active="false" data-ed-pb-active-tab="${defaultTab}">` +
    `<div class="v2-pb-head">${tabsHtml}<span class="v2-pb-meta" data-pb-plans-label="${esc(planCountLabel)}">${esc(metaInitial)}</span></div>` +
    `<div class="v2-pb-stage" data-ed-pb-stage="1">${strategyPaneHtml}${dossierPaneHtml}</div>` +
    '</div>'
  );
}

function syncBossSpreadDiffUi(
  spread: HTMLElement,
  data: ExtractedBossSpread,
  diff: Difficulty,
  ctx?: EditorialHydrationContext,
): void {
  spread.dataset['v2ActiveDiff'] = diff;
  spread.querySelectorAll<HTMLElement>('.v2-folio-bar [data-ed-diff]').forEach((btn) => {
    const isOn = btn.dataset['edDiff'] === diff;
    btn.setAttribute('aria-pressed', isOn ? 'true' : 'false');
    btn.classList.toggle('active', isOn);
  });

  spread.querySelectorAll<HTMLElement>('.v2-mode-pane[data-v2-mode]').forEach((pane) => {
    pane.hidden = pane.dataset['v2Mode'] !== diff;
  });

  const activeMons = data.hydratedRosters[diff];
  const capLv = getCapForDiff(data, diff);
  const activeTid = getTidForDiff(data, diff);

  const regNum = spread.querySelector<HTMLElement>('[data-v2-reg-num]');
  if (regNum) {
    regNum.textContent = `${data.typeLabel.toUpperCase()} · ${activeMons.length} MONS`;
  }

  const rosterCnt = spread.querySelector<HTMLElement>('[data-v2-roster-count]');
  if (rosterCnt) {
    rosterCnt.textContent = `TACTICAL ROSTER · ${activeMons.length} POKÉMON`;
  }

  const dossierBtn = spread.querySelector<HTMLElement>('.v2-dossier-btn[data-trainer-link]');
  if (dossierBtn && activeTid) {
    dossierBtn.dataset['trainerLink'] = activeTid;
  }

  const scoutBand = spread.querySelector<HTMLElement>('.v2-scout-band');
  if (scoutBand) {
    scoutBand.innerHTML = buildScoutingInnerHtml(activeMons, diff, capLv, ctx);
  }
}

export function upgradeBossSpreadV2(spread: HTMLElement, ctx?: EditorialHydrationContext): void {
  const prevSubhdr = spread.previousElementSibling ?? spread.closest('.vblock')?.previousElementSibling;
  if (
    prevSubhdr &&
    prevSubhdr.matches('h4.sec-subhdr') &&
    !prevSubhdr.id &&
    (prevSubhdr.querySelector('use[href="#ic-swords"]') !== null ||
      prevSubhdr.textContent?.trim() === 'Milestone Battle Guide')
  ) {
    prevSubhdr.remove();
  }

  if (spread.dataset['edV2Boss'] === '1') {
    if (ctx) {
      refreshBossSpreadV2(spread, ctx);
    }
    return;
  }

  const data = extractBossSpreadData(spread);
  hydrateRostersIfReady(data, ctx);
  bossSpreadStore.set(spread, data);

  const doc = spread.ownerDocument;
  const activeDiff = resolveActiveDiff(ctx);
  const trackerLabel = spread.querySelector<HTMLLabelElement>('label.trk-pill-lbl');
  const badgeBar = spread.querySelector<HTMLElement>('.badge-obtain-bar');

  if (trackerLabel) {
    upgradeTrackerActionPill(trackerLabel, 'Defeated', 'Defeated');
  }

  const kickerSegments = data.kicker
    .split(/\s*[·|]\s*/)
    .map((s) => s.trim().toUpperCase())
    .filter(Boolean);
  const kickerLead = kickerSegments[0] || 'BOSS';
  const folioSeen = new Set<string>([kickerLead]);
  const folioParts: Array<string> = [];
  const pushUniqueFolioPart = (raw: string): void => {
    for (const seg of raw.split(/\s*[·|]\s*/)) {
      const upper = seg.trim().toUpperCase();
      if (!upper) {
        continue;
      }
      let duplicate = false;
      for (const seen of folioSeen) {
        if (seen === upper || seen.includes(upper) || upper.includes(seen)) {
          duplicate = true;
          break;
        }
      }
      if (!duplicate) {
        folioSeen.add(upper);
        folioParts.push(upper);
      }
    }
  };
  for (let i = 1; i < kickerSegments.length; i++) {
    const seg = kickerSegments[i];
    if (seg) {
      pushUniqueFolioPart(seg);
    }
  }
  if (data.location) {
    pushUniqueFolioPart(data.location);
  }
  if (data.badgeName) {
    pushUniqueFolioPart(data.badgeName);
  }
  const folioSub = folioParts.length > 0 ? `· ${folioParts.join(' · ')}` : '';

  const normalCap = getCapForDiff(data, 'normal');
  const chalCap = getCapForDiff(data, 'challenge');

  const trainerEntry = data.trainerSlug ? TRAINER_PORTRAIT_ART[data.trainerSlug] : undefined;
  const wrapPoly = data.trainerSlug ? getTrainerArtWrapPolygon(data.trainerSlug, 'left') : null;
  const wrapStyle = wrapPoly ? ` style="shape-outside:${wrapPoly}"` : '';
  const trainerCutoutHtml = data.trainerSlug
    ? `<img class="v2-trainer-cutout" src="${esc(getTrainerArtUrl(data.trainerSlug))}" alt="${esc(data.name)}" width="${trainerEntry?.width ?? 180}" height="${trainerEntry?.height ?? 360}" loading="lazy" decoding="async"${wrapStyle} onerror="this.hidden=true">`
    : '';

  const quoteHtml = data.quote ? `<blockquote class="v2-pullquote">\u201c${esc(data.quote)}\u201d</blockquote>` : '';
  const extraProseHtml = data.storyExtraHtml ? `<p class="v2-story-note">${data.storyExtraHtml}</p>` : '';

  const activeMons = data.hydratedRosters[activeDiff];
  const activeTid = getTidForDiff(data, activeDiff);

  const modes: ReadonlyArray<Difficulty> = ['easy', 'normal', 'challenge'];
  const modePanesHtml = modes
    .map((mode) => {
      const hiddenAttr = mode !== activeDiff ? ' hidden' : '';
      const modeCap = getCapForDiff(data, mode);
      return `<div class="v2-mode-pane" data-v2-mode="${mode}"${hiddenAttr}>${renderV2LedgerGridHtml(data.hydratedRosters[mode], data.bossSlug, { ctx, capLv: modeCap, diffLabel: DIFF_UPPER_LABEL[mode], hasLeftScout: true })}</div>`;
    })
    .join('');

  const cleanLocForSpine = data.location
    .replaceAll(/\s*\([^)]*\)\s*/g, ' ')
    .replaceAll(/\s+/g, ' ')
    .trim();
  const spineTop = (
    data.kicker && data.kicker.toUpperCase() !== 'BOSS' ? data.kicker : cleanLocForSpine || 'BOSS'
  ).toUpperCase();
  const spineBottom = [data.badgeName || data.typeLabel, data.name].filter(Boolean).join(' · ').toUpperCase();

  const wrapper = doc.createElement('div');
  wrapper.className = 'v2-boss-shell';
  wrapper.innerHTML =
    '<header class="v2-folio-bar">' +
    `<div class="v2-folio-id"><span class="v2-folio-rule"></span><strong>${esc(kickerLead)}</strong><span>${esc(folioSub)}</span></div>` +
    '<div class="v2-ctrls">' +
    '<div class="v2-seg rounded-[4px]" role="group" aria-label="Difficulty">' +
    `<button type="button" class="rounded-[3px]" data-ed-diff="easy" aria-pressed="${activeDiff === 'easy'}">EASY</button>` +
    `<button type="button" class="rounded-[3px]" data-ed-diff="normal" aria-pressed="${activeDiff === 'normal'}">NORMAL${normalCap > 0 ? ` ${normalCap}` : ''}</button>` +
    `<button type="button" class="rounded-[3px]" data-ed-diff="challenge" aria-pressed="${activeDiff === 'challenge'}">CHALLENGE${chalCap > 0 ? ` ${chalCap}` : ''}</button>` +
    '</div>' +
    '</div>' +
    '</header>' +
    '<div class="ed-boss-tabs is-mobile-only" role="tablist" aria-label="Boss Spread Sections">' +
    '<button type="button" class="ed-boss-tab active" role="tab" aria-selected="true" data-active="true" data-ed-boss-tab="team">Team</button>' +
    '<button type="button" class="ed-boss-tab" role="tab" aria-selected="false" data-active="false" data-ed-boss-tab="playbook">Playbook</button>' +
    '<button type="button" class="ed-boss-tab" role="tab" aria-selected="false" data-active="false" data-ed-boss-tab="scouting">Scouting</button>' +
    '</div>' +
    '<div class="v2-boss-spread">' +
    `<aside class="v2-spine" aria-hidden="true"><span>${esc(spineTop)}</span><strong>${esc(spineBottom)}</strong></aside>` +
    '<section class="v2-boss-left">' +
    '<div class="v2-cover-stage">' +
    '<div class="v2-halftone" aria-hidden="true"></div>' +
    `<div class="v2-bleed-name" aria-hidden="true">${esc(data.name.toUpperCase())}</div>` +
    `<div class="v2-bleed-echo" aria-hidden="true">${esc(buildBleedEcho(data))}</div>` +
    '<div class="v2-reg-hdr">' +
    `<h2 class="v2-reg-title">${esc(data.name)}</h2>` +
    `<span class="v2-reg-num" data-v2-reg-num="1">${esc(data.typeLabel.toUpperCase())} · ${activeMons.length} MONS</span>` +
    '</div>' +
    `<div class="v2-wrap-stage">${trainerCutoutHtml}<p class="v2-deck">${data.storyDeckHtml}</p>${extraProseHtml}${quoteHtml}</div>` +
    '</div>' +
    '<div class="v2-brief-cols">' +
    `<div class="v2-brief-cell is-arena"><strong>Arena · Briefing</strong><div class="v2-brief-val">${data.arenaBriefHtml}</div></div>` +
    `<div class="v2-brief-cell is-reward"><strong>Reward · Unlock</strong><div class="v2-brief-val">${data.rewardHtml}</div></div>` +
    '</div>' +
    `<div class="v2-scout-band" data-ed-boss-panel="scouting" data-active="false">${buildScoutingInnerHtml(activeMons, activeDiff, getCapForDiff(data, activeDiff), ctx)}</div>` +
    '</section>' +
    '<section class="v2-boss-right">' +
    '<div class="v2-roster-bar" data-ed-boss-panel="team" data-active="true">' +
    `<span data-v2-roster-count="1">TACTICAL ROSTER · ${activeMons.length} POKÉMON</span>` +
    '<span class="v2-roster-acts">' +
    (activeTid
      ? `<button type="button" class="v2-calc-btn v2-dossier-btn v2-btn-sm" data-trainer-link="${esc(activeTid)}" data-tr-chal="${esc(data.chalTid)}" title="Open full trainer scouting dossier">Dossier</button>`
      : '') +
    '</span>' +
    '</div>' +
    `<div class="v2-mode-panes" data-ed-boss-panel="team" data-active="true">${modePanesHtml}</div>` +
    '</section>' +
    '</div>' +
    renderPlaybookHtml(data, ctx);

  if (trackerLabel) {
    const ctrls = wrapper.querySelector('.v2-ctrls');
    if (ctrls) {
      ctrls.append(trackerLabel);
    }
  }

  spread.replaceChildren();
  while (wrapper.firstChild) {
    spread.append(wrapper.firstChild);
  }
  if (badgeBar) {
    spread.append(badgeBar);
  }

  spread.classList.add('v2-plate', 'ed-grain');
  spread.dataset['gymAccent'] = data.gymAccent;
  spread.dataset['edV2Boss'] = '1';
  spread.dataset['edBossActiveTab'] = 'team';
  spread.dataset['v2ActiveDiff'] = activeDiff;

  // Match preceding Gym Trainers boxes (.gym-lead-card / .gym-tr-box) in this chapter to the Gym's accent.
  const chapterRoot = spread.closest('.chapter');
  if (chapterRoot) {
    const ordered = [...chapterRoot.querySelectorAll<HTMLElement>('.gym-lead-card, .gym-tr-box, .boss-spread')];
    const spreadIdx = ordered.indexOf(spread);
    for (let i = spreadIdx - 1; i >= 0; i -= 1) {
      const candidate = ordered[i];
      if (!candidate || candidate.matches('.boss-spread')) {
        break;
      }
      if (!candidate.dataset['gymAccent']) {
        candidate.dataset['gymAccent'] = data.gymAccent;
      }
    }
  }

  spread.addEventListener('click', (ev) => {
    if (!isElement(ev.target)) {
      return;
    }
    const pbPlanBtn = ev.target.closest<HTMLElement>('[data-v2-pb-toggle]');
    if (pbPlanBtn) {
      ev.stopPropagation();
      toggleEditorialPlaybookPlan(pbPlanBtn);
      return;
    }
    const pbTabBtn = ev.target.closest<HTMLElement>('[data-ed-pb-tab]');
    if (pbTabBtn) {
      ev.stopPropagation();
      activateEditorialPlaybookTab(pbTabBtn);
      return;
    }
    const diffBtn = ev.target.closest<HTMLElement>('.v2-folio-bar [data-ed-diff]');
    if (!diffBtn) {
      return;
    }
    const nextRaw = diffBtn.dataset['edDiff'];
    if (nextRaw === 'easy' || nextRaw === 'normal' || nextRaw === 'challenge') {
      syncBossSpreadDiffUi(spread, data, nextRaw, ctx);
    }
  });
}

export function refreshBossSpreadV2(spread: HTMLElement, ctx: EditorialHydrationContext): void {
  if (spread.dataset['edV2Boss'] !== '1') {
    upgradeBossSpreadV2(spread, ctx);
    return;
  }
  const data = bossSpreadStore.get(spread);
  if (!data) {
    return;
  }

  const activeDiff = resolveActiveDiff(ctx);
  if (ctx.dataReady) {
    hydrateRostersIfReady(data, ctx);
    const modes: ReadonlyArray<Difficulty> = ['easy', 'normal', 'challenge'];
    for (const mode of modes) {
      const pane = spread.querySelector<HTMLElement>(`.v2-mode-pane[data-v2-mode="${mode}"]`);
      if (pane) {
        const modeCap = getCapForDiff(data, mode);
        pane.innerHTML = renderV2LedgerGridHtml(data.hydratedRosters[mode], data.bossSlug, {
          ctx,
          capLv: modeCap,
          diffLabel: DIFF_UPPER_LABEL[mode],
          hasLeftScout: true,
        });
      }
    }

    const easyBtn = spread.querySelector<HTMLElement>('.v2-folio-bar [data-ed-diff="easy"]');
    const normBtn = spread.querySelector<HTMLElement>('.v2-folio-bar [data-ed-diff="normal"]');
    const chalBtn = spread.querySelector<HTMLElement>('.v2-folio-bar [data-ed-diff="challenge"]');
    const normalCap = getCapForDiff(data, 'normal');
    const chalCap = getCapForDiff(data, 'challenge');
    if (easyBtn) {
      easyBtn.textContent = 'EASY';
    }
    if (normBtn && normalCap > 0) {
      normBtn.textContent = `NORMAL ${normalCap}`;
    }
    if (chalBtn && chalCap > 0) {
      chalBtn.textContent = `CHALLENGE ${chalCap}`;
    }

    const typesList = ctx.types.length > 0 ? ctx.types : TYPES;
    spread.querySelectorAll<HTMLElement>('.v2-cc-mv-bar[data-mv-id]').forEach((bar) => {
      const mvIdRaw = bar.dataset['mvId'] || '';
      const mvId = Number.parseInt(mvIdRaw, 10);
      if (!Number.isFinite(mvId)) {
        return;
      }
      const row = lookupMoveRow(ctx.movesDb, mvId) ?? MOVES[mvIdRaw];
      const typeName = row ? typesList[Number(row[1])] : undefined;
      if (typeName) {
        bar.className = `v2-cc-mv-bar tp-${normalizeTypeSlug(typeName)}`;
      }
    });
  }

  const cb = spread.querySelector<HTMLInputElement>('.v2-folio-bar input.trk-cb[data-trk]');
  const trkLbl = cb?.closest<HTMLLabelElement>('label.trk-pill-lbl');
  if (trkLbl && isHtmlElement(trkLbl)) {
    upgradeTrackerActionPill(trkLbl, 'Defeated', 'Defeated');
  }

  syncBossSpreadDiffUi(spread, data, activeDiff, ctx);
}
