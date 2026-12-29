import { upgradeEncounterMoves } from './engine-encounter-moves';
import { guideWindow } from './guide-window';
import { STORAGE_KEYS, readStored, writeStored } from '../storage';
import { aspertiaText } from './aspertia';
import {
  firstJourneyEncounter,
  isUnwrittenSuppressedStatic,
  staticAnchorKey,
  UNWRITTEN_POSTGAME_JOHTO_STATIC_KEYS,
} from '../legendary-encounters';
import { prepareAtlasChange } from './atlas-options';
import { showGuideDialog } from '../guide-dialog';
import { mount, unmount } from 'svelte';
import AtlasLayerButton from '../components/guide/AtlasLayerButton.svelte';
import { battleTrainer, trainerProgressEntry } from './battle-records';
import { atlasSections } from './atlas-key';
import type { AtlasKeyEntry } from './atlas-key';
import { atlasOptionHtml, syncAtlasOptions } from './atlas-options';
import { casteliaGymRoute } from '../castelia-gym';
import {
  GYM_ANCHOR_ZONE,
  GYM_PRIMARY_ZONE,
  bindGymOverlayInteractions,
  buildGymLegendHtml,
  buildGymOverlaySvgHtml,
  hasGymOverlay,
} from './gym-overlays';
import { normalizeKey } from '../text-utils';
import { scrollBehavior } from '../guide-motion';
import { placeMarkers } from '../atlas-layout';
import {
  formatGateInteriorButtonLabel,
  resolveRouteGate,
  resolveRouteGatePin,
  wantsGateInterior,
} from '../route-gates';
import { upgradeStaticRoutes } from '../atlas-statics';
import { giftRowTarget, giftTargets } from '../atlas-gifts';
import { grottoMapTarget } from '../where-map';
import { isElement, isHtmlElement, isNode, replaceElementWithHtml } from '../dom-guards';
import type { Difficulty, MapMeta } from '../types';
import { ITEM_ICONS, getMapImg, replaceUiEmojis, esc } from '../assets';
import { resolveActThreeZoneAnchor } from '../act-three-index';
import {
  MAPS_META,
  coreReady,
  dexIdxReady,
  dexReady,
  trMonsReady,
  ensureCoreLoaded,
  ensureDexIndexLoaded,
  ensureTrMonsLoaded,
  getIdMapSync,
} from '../data';
import { TRK, appState } from '../state.svelte';
import { ensureMapBoundsLoaded, getMapBoundsSync } from '../extras-data';
import {
  TRAIL_BREAK_JUMP_FX,
  TRAIL_LIFETIME_MS,
  appendTrailPoint,
  buildOrthogonalCorner,
  facingAngleDeg,
  findLiveAtlasMatches,
  getLiveLocationSnapshot,
  getLivePeersSnapshot,
  liveLocation,
  livePeers,
  pickPrimaryAtlasMapKey,
  projectLiveTrailForMap,
  pruneTrailPoints,
  sampleOrthogonalPath,
} from '../live-location';
import type {
  LiveLocationState,
  LivePeerSession,
  LiveTrailPoint,
  LiveWorldPosition,
  ProjectedTrailPoint,
} from '../live-location';
import { resolveGrottoAnchor } from '../specific-anchors';
import { canModalScrollInDirection } from '../modal-scroll';
import { dismissDialog, presentDialog } from '../native-dialog';
import { upgradeEditorialSpreads } from './index';
import { buildBossScoutingPanelHtml } from './editorial';
import {
  enableKeyboardAction,
  isHtmlAnchorElement,
  isHtmlDialogElement,
  isModalOpen,
  routeGateMaps,
} from './engine-context';
import type {
  AtlasController,
  AtlasViewportJob,
  GuideDomRoot,
  GuideEngineContext,
  GuideMapMeta,
  GuideMapPin,
} from './engine-context';
import {
  _buildBossScoutingInnerHtml,
  _editorialScoutingCtx,
  _mapLayerMenuRow,
  _refreshBossScoutingBars,
  atlasPinItemKey,
  cleanPin,
  grottoOrdinalInZone,
  pinTooltipHtml,
  renderStaticCard,
  routeGateTooltipHtml,
} from './engine-renderers';
import { isPinTrackerDone, resolveMapPinTracker } from './pin-tracker';

function _writeAtlasViewport(job: AtlasViewportJob): void {
  const { vp, W, H, pins, markers, controls } = job;
  const positions = placeMarkers(markers, W, H, controls);
  const NS = 'http://www.w3.org/2000/svg';
  let svg = vp.querySelector<SVGSVGElement>('svg.atlas-leaders');
  const segByPi = new Map<string, SVGGElement>();
  if (svg) {
    for (const node of svg.querySelectorAll<SVGGElement>('g.al-seg[data-pi]')) {
      const key = node.dataset['pi'];
      if (key !== undefined) {
        segByPi.set(key, node);
      }
    }
  }
  const dotByPi = new Map<string, HTMLElement>();
  for (const node of vp.querySelectorAll<HTMLElement>('.al-dot-pin[data-pi]')) {
    const key = node.dataset['pi'];
    if (key !== undefined) {
      dotByPi.set(key, node);
    }
  }
  for (let i = 0; i < pins.length; i++) {
    const el = pins[i];
    const anchor = markers[i];
    const pos = positions[i];
    if (!el || !anchor || !pos) {
      continue;
    }
    const pi = el.dataset['pi'] ?? '';
    const lk = el.dataset['lk'] || 'item';
    const { x, y, width, height } = pos;
    const nx = +((x / W) * 100).toFixed(4);
    const ny = +((y / H) * 100).toFixed(4);
    const axp = (anchor.x / W) * 100;
    const ayp = (anchor.y / H) * 100;
    const leftStr = `${nx}%`;
    const topStr = `${ny}%`;
    if (el.style.left !== leftStr) {
      el.style.left = leftStr;
    }
    if (el.style.top !== topStr) {
      el.style.top = topStr;
    }
    const dx = anchor.x - x;
    const dy = anchor.y - y;
    const needsLine = Math.abs(dx) > width / 2 || Math.abs(dy) > height / 2;
    // Collision offsets affect only the connector. The arrow describes travel.
    let seg = segByPi.get(pi) || null;
    let dot = dotByPi.get(pi) || null;
    if (needsLine) {
      if (!svg) {
        svg = document.createElementNS(NS, 'svg');
        svg.setAttribute('class', 'atlas-leaders');
        svg.setAttribute('viewBox', '0 0 100 100');
        svg.setAttribute('preserveAspectRatio', 'none');
        const imgEl = vp.querySelector('img.atlas-img');
        if (imgEl?.nextSibling) {
          vp.insertBefore(svg, imgEl.parentElement === vp ? imgEl.nextSibling : vp.firstChild);
        } else {
          vp.append(svg);
        }
      }
      if (!seg) {
        seg = document.createElementNS(NS, 'g');
        seg.setAttribute('class', `al-seg al-${lk}`);
        seg.dataset['pi'] = pi;
        const l1 = document.createElementNS(NS, 'line');
        l1.setAttribute('class', 'al-bg');
        l1.setAttribute('vector-effect', 'non-scaling-stroke');
        const l2 = document.createElementNS(NS, 'line');
        l2.setAttribute('class', 'al-fg');
        l2.setAttribute('vector-effect', 'non-scaling-stroke');
        seg.append(l1);
        seg.append(l2);
        svg.append(seg);
        segByPi.set(pi, seg);
      }
      for (const ln of seg.children) {
        ln.setAttribute('x1', String(axp));
        ln.setAttribute('y1', String(ayp));
        ln.setAttribute('x2', String(nx));
        ln.setAttribute('y2', String(ny));
      }
      if (!dot) {
        dot = document.createElement('span');
        dot.className = `al-dot-pin al-${lk}`;
        dot.dataset['pi'] = pi;
        vp.insertBefore(dot, el);
        dotByPi.set(pi, dot);
      }
      if (el.classList.contains('grotto-target')) {
        seg.classList.add('grotto-target');
        dot.classList.add('grotto-target');
      }
      const axStr = `${axp}%`;
      const ayStr = `${ayp}%`;
      if (dot.style.left !== axStr) {
        dot.style.left = axStr;
      }
      if (dot.style.top !== ayStr) {
        dot.style.top = ayStr;
      }
    } else {
      if (seg) {
        seg.remove();
        segByPi.delete(pi);
      }
      if (dot) {
        dot.remove();
        dotByPi.delete(pi);
      }
    }
  }
}

function resolveViewportZid(vp: Element): string {
  return (
    vp.closest<HTMLElement>('#atlas-modal-body')?.dataset['zid'] ||
    vp.closest<HTMLElement>('[data-zid]')?.dataset['zid'] ||
    vp.querySelector<HTMLElement>('img[data-map]')?.dataset['map'] ||
    ''
  );
}

function _resolveRowZoneId(row: Element): string | null {
  const zidHost = row.closest<HTMLElement>('[data-zid]');
  if (zidHost?.dataset['zid']) {
    return zidHost.dataset['zid'];
  }
  const zoneEl = row.closest('[id^="zone-"], [id^="wm-zone-"]');
  if (zoneEl) {
    const m = zoneEl.id.match(/^(?:wm-)?zone-(\d+)$/);
    if (m?.[1]) {
      return m[1];
    }
  }
  const hover = row.getAttribute('onmouseenter') || '';
  const hm = hover.match(/hiZonePin\((\d+),/);
  if (hm?.[1]) {
    return hm[1];
  }
  if (hover.includes('hiCastelia(')) {
    return '32';
  }
  return null;
}

function _upgradeRouteGateRow(
  row: Element,
  currentZid: number | string,
  gate: NonNullable<ReturnType<typeof resolveRouteGate>>,
): void {
  if (!isHtmlElement(row) || row.dataset['gateUpgraded'] === '1') {
    return;
  }
  row.dataset['gateUpgraded'] = '1';
  row.dataset['gateZid'] = String(gate.gateZid);
  row.dataset['gateNext'] = gate.nextAnchor;
  row.classList.add('ak-jump', 'ak-gate-row', 'v2-gate-row');
  row.removeAttribute('role');
  row.removeAttribute('tabindex');
  delete row.dataset['keyboardAction'];
  row.setAttribute('onclick', `event.preventDefault();jumpToRouteGate(${Number(currentZid)},${gate.gateZid},event)`);

  const textDiv = row.querySelector<HTMLElement>(':scope > div');
  if (textDiv) {
    textDiv.classList.add('min-w-0', 'flex-1');
  }

  const bold = row.querySelector('b');
  if (bold) {
    const existingLink = bold.closest<HTMLAnchorElement>('a.ak-link');
    const link = existingLink || document.createElement('a');
    link.className = 'ak-link';
    link.href = `#${gate.nextAnchor}`;
    link.dataset.warpBound = '1';
    link.setAttribute(
      'onclick',
      `event.preventDefault();event.stopPropagation();jumpToRouteGate(${Number(currentZid)},${gate.gateZid},event)`,
    );
    if (!existingLink) {
      const spanWrap = bold.closest('span.ak-link');
      if (spanWrap) {
        spanWrap.replaceWith(link);
        link.append(bold);
      } else {
        bold.replaceWith(link);
        link.append(bold);
      }
    }
  }

  const subEl = row.querySelector('.ak-sub');
  if (subEl) {
    subEl.textContent = gate.contentsSummary ? `${gate.nextTitle} · ${gate.contentsSummary}` : gate.nextTitle;
  }

  if (!row.querySelector('.ak-gate-btn')) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'ak-gate-btn v2-gl-inside v2-gate-in-btn shrink-0 whitespace-nowrap h-6 px-2 text-[10px]';
    btn.setAttribute(
      'aria-label',
      gate.contentsSummary
        ? `Open ${gate.gateTitle} interior (${gate.contentsSummary})`
        : `Open ${gate.gateTitle} interior`,
    );
    btn.title = gate.contentsSummary
      ? `Open ${gate.gateTitle} interior (${gate.contentsSummary}) - Alt / Shift+Click or hold map pin`
      : `Open ${gate.gateTitle} interior (Alt / Shift+Click or hold map pin)`;
    btn.setAttribute('onclick', `event.stopPropagation();openInteriorMap(${gate.gateZid})`);
    btn.textContent = formatGateInteriorButtonLabel(gate);
    row.append(btn);
  }
}

export function toggleAtlasLabels(chId: string, on: boolean): void {
  const box = document.getElementById(`atlas-${chId}`);
  if (box) {
    box.classList.toggle('show-labels', on);
  }
}

export function toggleAtlasLayer(chId: string, kind: string, on: boolean): void {
  const box = document.getElementById(`atlas-${chId}`);
  if (box) {
    box.classList.toggle(`hide-${kind}`, !on);
  }
}

export function hiZonePin(zid: number | string, idx: number | string, on: boolean): void {
  const anchorZid = GYM_ANCHOR_ZONE[Number(zid)];
  const ids = anchorZid ? [`zone-${zid}`, `zone-${anchorZid}`, `bt-z${zid}`] : [`zone-${zid}`, `bt-z${zid}`];
  for (const id of ids) {
    const card = document.getElementById(id);
    if (card) {
      card.querySelectorAll(`[data-pi="${idx}"]`).forEach((el) => el.classList.toggle('hi', on));
    }
  }
}

export function toggleCasteliaZoom(button: HTMLElement): void {
  const canvas = button.nextElementSibling;
  const magnified = button.getAttribute('aria-pressed') !== 'true';
  button.setAttribute('aria-pressed', String(magnified));
  if (canvas) {
    canvas.scrollLeft = (canvas.scrollWidth - canvas.clientWidth) / 2;
    canvas.scrollTop = (canvas.scrollHeight - canvas.clientHeight) / 2;
  }
}

export function hiCastelia(cid: string, on: boolean): void {
  document.querySelectorAll(`.cm-node[data-cid="${cid}"]`).forEach((el) => el.classList.toggle('hi', on));
}

function _setAtlasInteriorMode(on: boolean): void {
  const inner = document.querySelector('#atlas-modal .atlas-modal-inner');
  if (inner) {
    inner.classList.toggle('is-interior', !!on);
  }
  const key = document.querySelector<HTMLElement>('#atlas-modal-key');
  if (key) {
    key.hidden = !on;
    if (!on) {
      key.innerHTML = '';
    }
  }
  if (!on) {
    document.querySelector('#atlas-modal-foot')?.replaceChildren();
  }
  const mb = document.querySelector<HTMLElement>('#atlas-modal-body');
  if (mb && !on) {
    delete mb.dataset['interior'];
  }
}

function _interiorPoiSummary(pins: ReadonlyArray<GuideMapPin>): string {
  const n = (k: string | string[]) => pins.filter((p) => (Array.isArray(k) ? k.includes(p.k) : p.k === k)).length;
  const t = n('trainer');
  const i = n(['item', 'hidden', 'later', 'postgame']);
  const s = n(['static', 'gift']);
  const parts: string[] = [];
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

export function hiModalPin(idx: number | string, on: boolean): void {
  const mb = document.querySelector('#atlas-modal-body');
  if (mb) {
    mb.querySelectorAll(`[data-pi="${idx}"]`).forEach((el) => el.classList.toggle('hi', on));
  }
}

export function _mapAlreadyInlineInGuide(zid: number | string): boolean {
  // Gym floors with a boss anchor are inserted as their own walkthrough layouts.
  return Boolean(MAPS_META[String(zid)]?.ba);
}

function _interiorFooterHtml(zid: number | string, m: MapMeta): string {
  const acts: string[] = [];
  if (m.pz && MAPS_META[String(m.pz)]) {
    acts.push(
      `<button type="button" class="gm-walk-btn is-sec" onclick="exitInteriorMap(${zid})"><span class="gm-walk-arr is-back icon-[lucide--arrow-left] size-3.5 shrink-0" aria-hidden="true"></span><span>${esc(m.pt || 'Back to map')}</span></button>`,
    );
  }
  return acts.length
    ? `<div class="gm-foot-acts inline-flex min-w-0 flex-wrap items-center justify-end gap-1.5 ml-auto">${acts.join('')}</div>`
    : '';
}

export function _interiorNavHtml(zid: number | string, skipInlineMaps?: boolean): string {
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
      return atlasOptionHtml(f.l, Number(f.z) === Number(zid), { kind: 'floor', zone: Number(f.z), count: cnt });
    })
    .join('');
  return h;
}

const ATLAS_UNICODE_ARROW_RE = /[\u2190-\u2199\u21c4\u21d0-\u21d4\u2794\u279c-\u27a4]/gu;
const ATLAS_BIDI_ARROW_RE = /\s*[\u2194\u21c4\u21d4]\s*/gu;
const ATLAS_CODE_ARROW_RE = /^(?:[\u2190-\u2199\u21c4\u21d0-\u21d4\u2794\u279c-\u27a4]|->)$/;

function stripAtlasArrows(raw: string): string {
  return raw
    .replaceAll(ATLAS_BIDI_ARROW_RE, ' · ')
    .replaceAll(ATLAS_UNICODE_ARROW_RE, '')
    .replaceAll(/(?:^|\s)->(?:\s|$)/g, ' ')
    .replaceAll(/\s{2,}/g, ' ')
    .trim();
}

function sanitizeAtlasTooltipArrows(root: HTMLElement): void {
  const stack: Array<Node> = [root];
  while (stack.length > 0) {
    const node = stack.pop();
    if (!node) {
      continue;
    }
    if (node.nodeType === 3) {
      const val = node.nodeValue;
      if (val && ATLAS_UNICODE_ARROW_RE.test(val)) {
        ATLAS_UNICODE_ARROW_RE.lastIndex = 0;
        const cleaned = val
          .replaceAll(/\bFacing\s+\u2191/g, 'Facing North')
          .replaceAll(/\bFacing\s+\u2193/g, 'Facing South')
          .replaceAll(/\bFacing\s+\u2190/g, 'Facing West')
          .replaceAll(/\bFacing\s+\u2192/g, 'Facing East')
          .replaceAll(ATLAS_BIDI_ARROW_RE, ' · ')
          .replaceAll(ATLAS_UNICODE_ARROW_RE, '')
          .replaceAll(/\s{2,}/g, ' ');
        node.nodeValue = node.previousSibling ? cleaned : cleaned.replace(/^\s+/, '');
      }
      ATLAS_UNICODE_ARROW_RE.lastIndex = 0;
      continue;
    }
    if (isElement(node) && node.matches('svg, script, style')) {
      continue;
    }
    for (let i = node.childNodes.length - 1; i >= 0; i -= 1) {
      const child = node.childNodes[i];
      if (child) {
        stack.push(child);
      }
    }
  }
}

interface WarpSpanGeometry {
  ax: number;
  ay: number;
  widthPct?: number;
  heightPct?: number;
  angleDeg?: number;
}

interface GearStationWarpSpec {
  readonly key: string;
  readonly origAx: number;
  readonly origAy: number;
  readonly ax: number;
  readonly ay: number;
  readonly angleDeg: number;
}

// Pixel-measured centers on web/public/maps/66.webp (571x600, ring center 50.0%, 51.0%):
// each of the 8 platform stairs points radially outward into its doorway; south exit faces 90deg.
const GEAR_STATION_RING_CX = 50.0;
const GEAR_STATION_RING_CY = 51.0;

function gearRadialAngle(ax: number, ay: number): number {
  return Math.round((Math.atan2(ay - GEAR_STATION_RING_CY, ax - GEAR_STATION_RING_CX) * 180) / Math.PI);
}

const GEAR_STATION_WARPS: ReadonlyArray<GearStationWarpSpec> = [
  { key: 'single line', origAx: 72.26, origAy: 78.15, ax: 72.0, ay: 79.5, angleDeg: gearRadialAngle(72.0, 79.5) },
  {
    key: 'super single line',
    origAx: 84.39,
    origAy: 58.88,
    ax: 84.8,
    ay: 62.5,
    angleDeg: gearRadialAngle(84.8, 62.5),
  },
  { key: 'double line', origAx: 82.4, origAy: 39.62, ax: 84.8, ay: 41.2, angleDeg: gearRadialAngle(84.8, 41.2) },
  {
    key: 'super double line',
    origAx: 69.5,
    origAy: 24.67,
    ax: 72.0,
    ay: 24.0,
    angleDeg: gearRadialAngle(72.0, 24.0),
  },
  { key: 'wi-fi line', origAx: 17.68, origAy: 65.14, ax: 15.2, ay: 62.5, angleDeg: gearRadialAngle(15.2, 62.5) },
  {
    key: 'super multi line',
    origAx: 16.52,
    origAy: 42.7,
    ax: 15.2,
    ay: 41.2,
    angleDeg: gearRadialAngle(15.2, 41.2),
  },
  { key: 'multi line', origAx: 30.58, origAy: 80.1, ax: 28.0, ay: 79.5, angleDeg: gearRadialAngle(28.0, 79.5) },
  { key: 'anville town', origAx: 27.82, origAy: 26.61, ax: 28.0, ay: 24.0, angleDeg: gearRadialAngle(28.0, 24.0) },
  { key: 'nimbasa city', origAx: 47.54, origAy: 91.43, ax: 50.0, ay: 91.5, angleDeg: 90 },
];

function resolveGearStationWarp(pin: GuideMapPin, baseAx: number, baseAy: number): WarpSpanGeometry | null {
  const normLabel = stripAtlasArrows(cleanPin(pin.l || ''))
    .toLowerCase()
    .replaceAll(/\s+/g, ' ')
    .trim();
  if (Number(pin.tz ?? 0) === 62 || normLabel.includes('nimbasa')) {
    const south = GEAR_STATION_WARPS.at(-1);
    return south ? { ax: south.ax, ay: south.ay, angleDeg: south.angleDeg } : null;
  }
  if (normLabel) {
    for (const spec of GEAR_STATION_WARPS) {
      if (normLabel === spec.key) {
        return { ax: spec.ax, ay: spec.ay, angleDeg: spec.angleDeg };
      }
    }
  }
  let best: GearStationWarpSpec | null = null;
  let bestDist = Infinity;
  for (const spec of GEAR_STATION_WARPS) {
    const dist = Math.hypot(baseAx - spec.origAx, baseAy - spec.origAy);
    if (dist < bestDist) {
      bestDist = dist;
      best = spec;
    }
  }
  if (best && bestDist <= 10) {
    return { ax: best.ax, ay: best.ay, angleDeg: best.angleDeg };
  }
  return { ax: baseAx, ay: baseAy, angleDeg: gearRadialAngle(baseAx, baseAy) };
}

function warpSpanOrientation(warpSpan?: WarpSpanGeometry | null, mapMeta?: MapMeta): 'wide' | 'tall' | 'box' | null {
  const wPct = warpSpan?.widthPct ?? 0;
  const hPct = warpSpan?.heightPct ?? 0;
  if (wPct <= 0 && hPct <= 0) {
    return null;
  }
  if (wPct > 0 && hPct <= 0) {
    return 'wide';
  }
  if (hPct > 0 && wPct <= 0) {
    return 'tall';
  }
  const mapW = mapMeta?.w && mapMeta.w > 0 ? mapMeta.w : 100;
  const mapH = mapMeta?.h && mapMeta.h > 0 ? mapMeta.h : 100;
  const wPx = (wPct / 100) * mapW;
  const hPx = (hPct / 100) * mapH;
  if (wPx > hPx * 1.35) {
    return 'wide';
  }
  if (hPx > wPx * 1.35) {
    return 'tall';
  }
  return 'box';
}

function warpSpanClasses(warpSpan?: WarpSpanGeometry | null, mapMeta?: MapMeta): string {
  const orient = warpSpanOrientation(warpSpan, mapMeta);
  if (!orient) {
    return '';
  }
  if (orient === 'wide') {
    return ' is-span-warp is-wide-warp';
  }
  if (orient === 'tall') {
    return ' is-span-warp is-tall-warp';
  }
  return ' is-span-warp';
}

function warpSpanStyleString(warpSpan?: WarpSpanGeometry | null): string {
  if (!warpSpan) {
    return '';
  }
  let out = '';
  if (warpSpan.widthPct) {
    out += `;--warp-w:${warpSpan.widthPct}%`;
  }
  if (warpSpan.heightPct) {
    out += `;--warp-h:${warpSpan.heightPct}%`;
  }
  return out;
}

function resolveWarpSpanGeometry(
  zid: number | string,
  pin: GuideMapPin | undefined,
  mapMeta?: MapMeta,
  isRouteGate = false,
): WarpSpanGeometry | null {
  if (!pin || (pin.k !== 'warp' && !isRouteGate)) {
    return null;
  }
  const baseAx = Number(pin.ax ?? pin.x);
  const baseAy = Number(pin.ay ?? pin.y);
  const numZid = Number(zid);

  // Gear Station (zid 66): circular hub with 8 radial platform stairs + centered south exit.
  if (numZid === 66 && pin.k === 'warp') {
    return resolveGearStationWarp(pin, baseAx, baseAy);
  }

  const spanPin = pin as GuideMapPin & { w?: number; h?: number; span?: number };
  const rawW = spanPin.w ?? spanPin.span;
  const rawH = spanPin.h;
  const hasW = typeof rawW === 'number' && Number.isFinite(rawW) && rawW > 0;
  const hasH = typeof rawH === 'number' && Number.isFinite(rawH) && rawH > 0;
  if (hasW || hasH) {
    const geom: WarpSpanGeometry = { ax: baseAx, ay: baseAy };
    if (hasW) {
      geom.widthPct = Math.min(72, Math.max(0.5, rawW));
    }
    if (hasH) {
      geom.heightPct = Math.min(72, Math.max(0.5, rawH));
    }
    return geom;
  }

  const tz = Number(pin.tz ?? 0);

  // Standard 3-tile E-W route/city gate interiors (423x350): center on the 3-tile vertical archway.
  if (mapMeta?.int === 1 && mapMeta.w === 423 && mapMeta.h === 350 && Math.abs(baseAy - 55.2) < 1.5) {
    return { ax: baseAx, ay: 60.46, heightPct: 18 };
  }
  // Standard 3-tile N-S route/city gate interiors (313x442): center on the 3-tile horizontal archway.
  if (mapMeta?.int === 1 && mapMeta.w === 313 && mapMeta.h === 442 && Math.abs(baseAx - 44.09) < 1.5) {
    return { ax: 49.97, ay: baseAy, widthPct: 18 };
  }

  // Join Avenue (zid 490): symmetric north/south double-doors aligned with concourse axis.
  if (numZid === 490) {
    if (baseAy > 80) {
      return { ax: 51.52, ay: baseAy, widthPct: 26 };
    }
    if (baseAy < 25) {
      return { ax: 51.52, ay: baseAy, widthPct: 21 };
    }
  }
  // Nimbasa Amusement Park (zid 64): west 4-tile illuminated gate back to Nimbasa City.
  if (numZid === 64 && (tz === 62 || baseAx < 15)) {
    return { ax: 6.4, ay: 41.5, heightPct: 18 };
  }
  // Nimbasa City (zid 62): east 5-tile illuminated Amusement Park gate & south Join Avenue archway.
  if (numZid === 62) {
    if (tz === 64) {
      return { ax: 76.67, ay: 58.6, heightPct: 12 };
    }
    if (tz === 490) {
      return { ax: 68.66, ay: 90.38, widthPct: 6.5 };
    }
  }
  // Route 4 North (zid 326): north Join Avenue archway.
  if (numZid === 326 && tz === 490 && baseAy < 10) {
    return { ax: 79.12, ay: 5.1, widthPct: 6.5 };
  }
  // Route 5 (zid 329): west 3-tile Driftveil Drawbridge entrance.
  if (numZid === 329 && tz === 253) {
    return { ax: 9.17, ay: 52.13, heightPct: 13 };
  }
  // Driftveil Drawbridge (zid 253): east 7-tile span exit to Route 5.
  if (numZid === 253 && tz === 329) {
    return { ax: 97.09, ay: 50.0, heightPct: 20 };
  }
  // Virbank Complex Outer/Inner (456/457): 5-tile wide archway.
  if (numZid === 456 && tz === 457) {
    return { ax: 51.8, ay: 81.73, widthPct: 10 };
  }
  if (numZid === 457 && tz === 456) {
    return { ax: 50.5, ay: 15.18, widthPct: 14 };
  }
  // Castelia Park (zid 500): east 3-tile Castelia Sewers exit.
  if (numZid === 500 && tz === 495) {
    return { ax: 65.71, ay: 70.5, heightPct: 14 };
  }
  // Musical Theater (zid 77) & Old Nimbasa Gym (zid 585): 3-tile south doors.
  if (numZid === 77 && tz === 62 && baseAy > 80) {
    return { ax: 50.0, ay: 84.42, widthPct: 9 };
  }
  if (numZid === 585 && tz === 64 && baseAy > 80) {
    return { ax: 29.0, ay: 89.1, widthPct: 8 };
  }
  // Victory Road wide 7-tile ceremonial gates (587, 588, 594).
  if ((numZid === 587 || numZid === 594) && tz === 573 && baseAy > 80) {
    return { ax: 82.82, ay: 89.73, widthPct: 10.5 };
  }
  if ((numZid === 587 || numZid === 594) && tz === 588 && baseAx < 20) {
    return { ax: 18.68, ay: 28.08, widthPct: 10.5 };
  }
  if (numZid === 588 && (tz === 587 || tz === 594) && baseAy > 70) {
    return { ax: 68.69, ay: 81.67, widthPct: 29 };
  }
  return null;
}

export function resolveWarpArrowAngle(
  x: number,
  y: number,
  label = '',
  warpSpan?: WarpSpanGeometry | null,
  mapMeta?: MapMeta,
): number {
  if (typeof warpSpan?.angleDeg === 'number' && Number.isFinite(warpSpan.angleDeg)) {
    return warpSpan.angleDeg;
  }
  const trimmed = label.trim();
  const isGenericExit = /^(?:\u2190\s*)?Exit\b/i.test(trimmed);

  // Explicit compass arrow prefixes always win.
  if (trimmed.startsWith('\u2191')) {
    return -90;
  }
  if (trimmed.startsWith('\u2193')) {
    return 90;
  }
  if (/^\u2190/u.test(trimmed) && !isGenericExit) {
    return 180;
  }

  // Interior room front exit mats ("Exit (...)" along the bottom half) face south.
  if (isGenericExit && y >= 55) {
    return 90;
  }

  // Multi-tile span orientation: tall vertical gates face E/W, wide horizontal doorways face N/S.
  const orient = warpSpanOrientation(warpSpan, mapMeta);
  if (orient === 'tall') {
    return x < 50 ? 180 : 0;
  }
  if (orient === 'wide') {
    return y >= 72 ? 90 : -90;
  }

  // Perimeter warps point outward across the nearest map border.
  if (y <= 15 || y >= 85 || x <= 15 || x >= 85) {
    if (Math.abs(x - 50) > Math.abs(y - 50)) {
      return x < 50 ? 180 : 0;
    }
    return y < 50 ? -90 : 90;
  }

  // Explicit downward drop hints face south.
  if (/\b(drop|down)\b/i.test(trimmed)) {
    return 90;
  }

  // Mid-map building doorways, staircases, gyms, stations, and cave entrances face north.
  return -90;
}

function renderWarpArrowHtml(
  x: number,
  y: number,
  label: string | undefined,
  warpSpan?: WarpSpanGeometry | null,
  mapMeta?: MapMeta,
): string {
  const angle = resolveWarpArrowAngle(x, y, label ?? '', warpSpan, mapMeta);
  return `<span aria-hidden="true" class="pointer-events-none icon-[lucide--arrow-right] size-[18px]" style="rotate:${angle}deg"></span>`;
}

function renderGateArrowHtml(x: number, y: number, warpSpan?: WarpSpanGeometry | null, mapMeta?: MapMeta): string {
  const orient = warpSpanOrientation(warpSpan, mapMeta);
  const angle =
    orient === 'tall'
      ? x < 50
        ? 180
        : 0
      : orient === 'wide'
        ? y >= 50
          ? 90
          : -90
        : Math.abs(x - 50) > Math.abs(y - 50)
          ? x < 50
            ? 180
            : 0
          : y < 50
            ? -90
            : 90;
  return `<span aria-hidden="true" class="pointer-events-none icon-[lucide--arrow-right] size-[18px]" style="rotate:${angle}deg"></span>`;
}

function applyWarpSpanClassesAndStyle(pin: HTMLElement, warpSpan: WarpSpanGeometry | null, mapMeta?: MapMeta): void {
  pin.classList.remove('is-span-warp', 'is-wide-warp', 'is-tall-warp');
  pin.style.removeProperty('--warp-w');
  pin.style.removeProperty('--warp-h');
  if (!warpSpan) {
    return;
  }
  pin.dataset['ax'] = String(warpSpan.ax);
  pin.dataset['ay'] = String(warpSpan.ay);
  pin.style.left = `${warpSpan.ax}%`;
  pin.style.top = `${warpSpan.ay}%`;
  const orient = warpSpanOrientation(warpSpan, mapMeta);
  if (orient) {
    pin.classList.add('is-span-warp');
    if (orient === 'wide') {
      pin.classList.add('is-wide-warp');
    } else if (orient === 'tall') {
      pin.classList.add('is-tall-warp');
    }
  }
  if (warpSpan.widthPct) {
    pin.style.setProperty('--warp-w', `${warpSpan.widthPct}%`);
  }
  if (warpSpan.heightPct) {
    pin.style.setProperty('--warp-h', `${warpSpan.heightPct}%`);
  }
}

function upgradeRouteGatePinToArrow(
  pin: HTMLElement,
  info: GuideMapPin,
  zid: number | string,
  mapMeta?: MapMeta,
  vp?: Element | null,
  pi?: number,
): void {
  const warpSpan = resolveWarpSpanGeometry(zid, info, mapMeta, true);
  const ax = warpSpan ? warpSpan.ax : Number(pin.dataset['ax'] ?? info.ax ?? info.x);
  const ay = warpSpan ? warpSpan.ay : Number(pin.dataset['ay'] ?? info.ay ?? info.y);
  pin.classList.remove('ap-interior');
  pin.classList.add('ap-warp', 'ap-gate');
  if (warpSpan) {
    applyWarpSpanClassesAndStyle(pin, warpSpan, mapMeta);
    if (vp && pi !== undefined) {
      vp.querySelector(`.al-dot-pin[data-pi="${pi}"]`)?.remove();
      vp.querySelector(`g.al-seg[data-pi="${pi}"]`)?.remove();
    }
  }
  pin.innerHTML = renderGateArrowHtml(ax, ay, warpSpan, mapMeta);
}

function _viewportMapKey(vp: HTMLElement): string {
  return (
    vp.dataset['zid'] ||
    vp.querySelector<HTMLElement>('img[data-map]')?.dataset['map'] ||
    vp.closest<HTMLElement>('#atlas-modal-body')?.dataset['zid'] ||
    ''
  );
}

interface TrailEdgeRender {
  readonly x1: string;
  readonly y1: string;
  readonly x2: string;
  readonly y2: string;
  readonly haloOp: string;
  readonly coreOp: string;
}

const SVG_NS = 'http://www.w3.org/2000/svg';

function _collectTrailEdges(
  segments: ReadonlyArray<ReadonlyArray<ProjectedTrailPoint>>,
  wallNow: number,
): Array<TrailEdgeRender> {
  const edges: Array<TrailEdgeRender> = [];
  for (const seg of segments) {
    for (let i = 1; i < seg.length; i++) {
      const a = seg[i - 1];
      const b = seg[i];
      if (!a || !b) {
        continue;
      }
      const ageMs = Math.max(0, wallNow - (a.at + b.at) * 0.5);
      const life = Math.max(0, 1 - ageMs / TRAIL_LIFETIME_MS);
      if (life <= 0.01) {
        continue;
      }
      const fade = life ** 1.35;
      edges.push({
        x1: a.x.toFixed(2),
        y1: a.y.toFixed(2),
        x2: b.x.toFixed(2),
        y2: b.y.toFixed(2),
        haloOp: (0.58 * fade).toFixed(3),
        coreOp: (0.94 * fade).toFixed(3),
      });
    }
  }
  return edges;
}

function _syncTrailGroup(group: SVGGElement, edges: ReadonlyArray<TrailEdgeRender>, isCore: boolean): void {
  while (group.childElementCount > edges.length) {
    group.lastElementChild?.remove();
  }
  for (let i = 0; i < edges.length; i++) {
    const e = edges[i];
    if (!e) {
      continue;
    }
    let line = group.children[i] as SVGLineElement | undefined;
    if (!line) {
      line = document.createElementNS(SVG_NS, 'line');
      line.setAttribute('vector-effect', 'non-scaling-stroke');
      group.append(line);
    }
    line.setAttribute('x1', e.x1);
    line.setAttribute('y1', e.y1);
    line.setAttribute('x2', e.x2);
    line.setAttribute('y2', e.y2);
    line.setAttribute('opacity', isCore ? e.coreOp : e.haloOp);
  }
}

function _updateViewportTrail(
  vp: HTMLElement,
  sid: string,
  segments: ReadonlyArray<ReadonlyArray<ProjectedTrailPoint>>,
  isLive: boolean,
  isCurrentZone: boolean,
  wallNow: number,
  color?: string,
): void {
  const existing = [...vp.querySelectorAll<SVGSVGElement>(':scope > svg.atlas-player-trail')].find(
    (el) => (el.dataset['sid'] || 'self') === sid,
  );
  if (segments.length === 0) {
    existing?.remove();
    return;
  }
  const edges = _collectTrailEdges(segments, wallNow);
  if (edges.length === 0) {
    existing?.remove();
    return;
  }
  let svg = existing;
  if (!svg) {
    svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('class', 'atlas-player-trail');
    svg.dataset['sid'] = sid;
    svg.setAttribute('viewBox', '0 0 100 100');
    svg.setAttribute('preserveAspectRatio', 'none');
    svg.setAttribute('aria-hidden', 'true');
    const halo = document.createElementNS(SVG_NS, 'g');
    halo.setAttribute('class', 'apt-halo');
    const core = document.createElementNS(SVG_NS, 'g');
    core.setAttribute('class', 'apt-core');
    svg.append(halo, core);
    vp.append(svg);
  }
  svg.classList.toggle('is-live', isLive);
  svg.classList.toggle('is-past', !isCurrentZone);
  svg.classList.toggle('is-peer', sid !== 'self');
  if (color) {
    svg.style.setProperty('--pin-color', color);
  } else {
    svg.style.removeProperty('--pin-color');
  }
  const haloGroup = svg.querySelector<SVGGElement>(':scope > g.apt-halo');
  const coreGroup = svg.querySelector<SVGGElement>(':scope > g.apt-core');
  if (haloGroup && coreGroup) {
    _syncTrailGroup(haloGroup, edges, false);
    _syncTrailGroup(coreGroup, edges, true);
  }
}

interface SessionAnim {
  zoneId: number | null;
  from: LiveWorldPosition | null;
  corner: { readonly x: number; readonly y: number; readonly z: number } | null;
  cornerCommitted: boolean;
  to: LiveWorldPosition | null;
  cur: LiveWorldPosition | null;
  startPerfMs: number;
  durationMs: number;
  lastPacketPerfMs: number;
  active: boolean;
  visualTrail: Readonly<Record<string, ReadonlyArray<LiveTrailPoint>>>;
}

function _createSessionAnim(): SessionAnim {
  return {
    zoneId: null,
    from: null,
    corner: null,
    cornerCommitted: false,
    to: null,
    cur: null,
    startPerfMs: 0,
    durationMs: 0,
    lastPacketPerfMs: 0,
    active: false,
    visualTrail: {},
  };
}

function _pruneSessionTrail(anim: SessionAnim, wallNow: number): boolean {
  let any = false;
  const next: Record<string, ReadonlyArray<LiveTrailPoint>> = {};
  for (const [zid, pts] of Object.entries(anim.visualTrail)) {
    const fresh = pruneTrailPoints(pts, wallNow);
    if (fresh.length > 0) {
      next[zid] = fresh;
      any = true;
    }
  }
  anim.visualTrail = next;
  return any;
}

function _syncSessionAnimTarget(
  anim: SessionAnim,
  zoneId: number | null,
  pos: LiveWorldPosition | null,
  storeTrail: Readonly<Record<string, ReadonlyArray<LiveTrailPoint>>>,
  wallNow: number,
  perfNow: number,
): void {
  if (zoneId === null || !pos) {
    anim.zoneId = zoneId;
    anim.from = null;
    anim.corner = null;
    anim.cornerCommitted = false;
    anim.to = null;
    anim.cur = null;
    anim.active = false;
    if (Object.keys(storeTrail).length === 0) {
      anim.visualTrail = {};
    }
    return;
  }

  const sameZone = anim.zoneId === zoneId && anim.cur !== null;
  const sameTarget =
    sameZone &&
    anim.to !== null &&
    anim.to.x === pos.x &&
    anim.to.y === pos.y &&
    anim.to.z === pos.z &&
    anim.to.facing === pos.facing;

  if (!sameZone) {
    anim.zoneId = zoneId;
    anim.from = pos;
    anim.corner = null;
    anim.cornerCommitted = false;
    anim.to = pos;
    anim.cur = pos;
    anim.active = false;
    anim.startPerfMs = perfNow;
    anim.durationMs = 0;
    anim.lastPacketPerfMs = perfNow;
    const seeded = pruneTrailPoints(storeTrail[String(zoneId)] ?? [], wallNow);
    if (seeded.length > 0) {
      anim.visualTrail = { ...anim.visualTrail, [String(zoneId)]: seeded };
    } else {
      anim.visualTrail = appendTrailPoint(anim.visualTrail, zoneId, pos, wallNow, true);
    }
    return;
  }

  if (sameTarget || !anim.cur) {
    return;
  }

  if (anim.active && anim.from && anim.to) {
    const u = anim.durationMs > 0 ? Math.min(1, (perfNow - anim.startPerfMs) / anim.durationMs) : 1;
    const sampled = sampleOrthogonalPath(anim.from, anim.corner, anim.to, u);
    anim.cur = sampled.pos;
    if (sampled.passedCorner && anim.corner && !anim.cornerCommitted) {
      anim.cornerCommitted = true;
      anim.visualTrail = appendTrailPoint(
        anim.visualTrail,
        zoneId,
        { ...anim.corner, facing: anim.to.facing },
        wallNow,
      );
    }
  }

  const isBurst = perfNow - anim.lastPacketPerfMs < 2;
  const startPos = isBurst && anim.to ? anim.to : anim.cur;
  anim.lastPacketPerfMs = perfNow;
  const distXZ = Math.hypot(pos.x - startPos.x, pos.z - startPos.z);
  const isWarp = distXZ > TRAIL_BREAK_JUMP_FX;
  const onlyTurned = distXZ === 0 && pos.y === startPos.y;

  if (isBurst || isWarp || onlyTurned || _prefersReducedMotion()) {
    if (isBurst && anim.to) {
      anim.visualTrail = appendTrailPoint(anim.visualTrail, zoneId, anim.to, wallNow);
    }
    anim.from = pos;
    anim.corner = null;
    anim.cornerCommitted = false;
    anim.to = pos;
    anim.cur = pos;
    anim.active = false;
    anim.durationMs = 0;
    if (!onlyTurned) {
      anim.visualTrail = appendTrailPoint(anim.visualTrail, zoneId, pos, wallNow, isWarp);
    }
    return;
  }

  anim.visualTrail = appendTrailPoint(anim.visualTrail, zoneId, startPos, wallNow);
  anim.from = startPos;
  anim.corner = buildOrthogonalCorner(startPos, pos, pos.facing);
  anim.cornerCommitted = false;
  anim.to = pos;
  anim.cur = { ...startPos, facing: pos.facing };
  anim.startPerfMs = perfNow;
  anim.durationMs = 85;
  anim.active = true;
}

function _stepSessionAnim(anim: SessionAnim, perfNow: number, wallNow: number): boolean {
  if (!anim.active || !anim.from || !anim.to || anim.zoneId === null) {
    return false;
  }
  const u = anim.durationMs > 0 ? Math.min(1, (perfNow - anim.startPerfMs) / anim.durationMs) : 1;
  const sampled = sampleOrthogonalPath(anim.from, anim.corner, anim.to, u);
  anim.cur = sampled.pos;
  if (sampled.passedCorner && anim.corner && !anim.cornerCommitted) {
    anim.cornerCommitted = true;
    anim.visualTrail = appendTrailPoint(
      anim.visualTrail,
      anim.zoneId,
      { ...anim.corner, facing: anim.to.facing },
      wallNow,
    );
  }
  if (u >= 1) {
    anim.active = false;
    anim.cur = anim.to;
    anim.from = anim.to;
    anim.corner = null;
    anim.visualTrail = appendTrailPoint(anim.visualTrail, anim.zoneId, anim.to, wallNow);
  }
  return true;
}

function _prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && Boolean(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches);
}

function _centerModalOnPlayerPin(): void {
  const mb = document.querySelector<HTMLElement>('#atlas-modal-body');
  const pin = mb?.querySelector<HTMLElement>('.atlas-player-pin');
  if (!mb || !pin) {
    return;
  }
  const mbRect = mb.getBoundingClientRect();
  const pinRect = pin.getBoundingClientRect();
  const targetLeft = mb.scrollLeft + (pinRect.left + pinRect.width / 2) - (mbRect.left + mb.clientWidth / 2);
  const targetTop = mb.scrollTop + (pinRect.top + pinRect.height / 2) - (mbRect.top + mb.clientHeight / 2);
  mb.scrollTo({
    left: Math.max(0, targetLeft),
    top: Math.max(0, targetTop),
    behavior: scrollBehavior(),
  });
}

function _readAutoFollow(): boolean {
  return readStored(STORAGE_KEYS.liveAutoFollow) !== '0';
}

export const atlasPinRecords = new WeakMap<HTMLElement, GuideMapPin>();

export function atlasPinPresentation(
  zid: number | string,
  p: GuideMapPin,
  mapMeta?: MapMeta,
  gate = false,
  warning = false,
) {
  const warpSpan = resolveWarpSpanGeometry(zid, p, mapMeta, Boolean(gate));
  let cls = 'atlas-pin ';
  let inner: string;
  const lbl = stripAtlasArrows(cleanPin(p.l));
  const tag = p.k !== 'warp' && p.k !== 'trainer' ? `<span class="ap-tag">${esc(lbl)}</span>` : '';
  if (p.k === 'event') {
    cls += 'ap-event';
    inner = esc(p.c || 'E') + tag;
  } else if (p.k === 'static' || p.k === 'gift' || p.k === 'trade') {
    cls += 'ap-special';
    inner = esc(p.c || (p.k === 'trade' ? '🤝' : '★')) + tag;
  } else if (p.k === 'trainer') {
    cls += warning ? 'ap-trainer tough-pin' : 'ap-trainer';
    inner = esc(p.c || 'T');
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
    if (gate) {
      cls += `ap-warp ap-gate${warpSpanClasses(warpSpan, mapMeta)}`;
      inner = renderGateArrowHtml(
        warpSpan ? warpSpan.ax : (p.ax ?? p.x),
        warpSpan ? warpSpan.ay : (p.ay ?? p.y),
        warpSpan,
        mapMeta,
      );
    } else {
      cls += 'ap-interior';
      inner = esc(p.c || 'B') + tag;
    }
  } else {
    cls += `ap-warp${warpSpanClasses(warpSpan, mapMeta)}`;
    inner = renderWarpArrowHtml(
      warpSpan ? warpSpan.ax : (p.ax ?? p.x),
      warpSpan ? warpSpan.ay : (p.ay ?? p.y),
      p.l,
      warpSpan,
      mapMeta,
    );
  }
  let pxS = warpSpan ? warpSpan.ax : Number(p.x);
  let pyS = warpSpan ? warpSpan.ay : Number(p.y);
  if (p.k === 'warp' || gate) {
    pxS = Math.round(Math.max(1.5, Math.min(98.5, pxS)) * 100) / 100;
    pyS = Math.round(Math.max(2, Math.min(98, pyS)) * 100) / 100;
  } else {
    pxS = Math.round(Math.max(3, Math.min(97, pxS)) * 100) / 100;
    pyS = Math.round(Math.max(3.5, Math.min(96.5, pyS)) * 100) / 100;
  }
  const ax = warpSpan ? warpSpan.ax : p.ax === undefined ? pxS : Number(p.ax);
  const ay = warpSpan ? warpSpan.ay : p.ay === undefined ? pyS : Number(p.ay);
  const warpSpanStyle = warpSpanStyleString(warpSpan);
  return { cls, inner, lbl, warpSpan, warpSpanStyle, pxS, pyS, ax, ay };
}

export function createAtlasController(ctx: GuideEngineContext): AtlasController {
  let atlasTip: HTMLElement | null = null;
  let _atlasTipW = 0;
  let _atlasTipH = 0;
  function showAtlasTip(
    e:
      | { currentTarget?: EventTarget | null; target?: EventTarget | null; clientX: number; clientY: number }
      | null
      | undefined,
    htmlStr: string,
  ): void {
    if (!atlasTip) {
      atlasTip = document.getElementById('atlas-tip');
    }
    if (!atlasTip || !htmlStr) {
      return;
    }
    const rawTgt = e && (e.currentTarget || e.target);
    const tgt = isElement(rawTgt) ? rawTgt : null;
    _atlasTipOwner = tgt ? tgt.closest('.atlas-pin, .al-dot-pin, .ak-row') || tgt : null;
    _bindAtlasTipGuards();
    if (tgt) {
      if (tgt.hasAttribute('title')) {
        tgt.removeAttribute('title');
      }
      const vp = tgt.closest('.atlas-viewport');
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
    sanitizeAtlasTooltipArrows(atlasTip);
    atlasTip.style.left = '0px';
    atlasTip.style.top = '0px';
    atlasTip.style.display = 'block';
    const r = atlasTip.getBoundingClientRect();
    _atlasTipW = r.width;
    _atlasTipH = r.height;
    if (e) {
      moveAtlasTip(e);
    }
  }

  function moveAtlasTip(e: { clientX: number; clientY: number }): void {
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
    let w = _atlasTipW;
    let h = _atlasTipH;
    if (!w && !h) {
      const r = atlasTip.getBoundingClientRect();
      w = r.width;
      h = r.height;
      _atlasTipW = w;
      _atlasTipH = h;
    }
    if (x + w > window.innerWidth - 10) {
      x = Math.max(8, e.clientX - w - pad);
    }
    if (y + h > window.innerHeight - 10) {
      y = Math.max(8, e.clientY - h - pad);
    }
    atlasTip.style.left = `${x}px`;
    atlasTip.style.top = `${y}px`;
  }
  function hideAtlasTip(): void {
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
  let _atlasTipOwner: Element | null = null;
  let _atlasTipGuarded = false;
  const _isAtlasTipOpen = (): boolean => atlasTip?.style.display === 'block';
  const _hideOpenAtlasTip = (): void => {
    if (_isAtlasTipOpen()) {
      hideAtlasTip();
    }
  };
  function _bindAtlasTipGuards(): void {
    if (_atlasTipGuarded) {
      return;
    }
    _atlasTipGuarded = true;
    document.addEventListener(
      'pointermove',
      (e) => {
        if (!_isAtlasTipOpen()) {
          return;
        }
        const o = _atlasTipOwner;
        if (!o?.isConnected || !isNode(e.target) || !o.contains(e.target)) {
          hideAtlasTip();
        }
      },
      { passive: true },
    );
    window.addEventListener('scroll', _hideOpenAtlasTip, { passive: true, capture: true });
    document.addEventListener('pointerdown', _hideOpenAtlasTip, { passive: true, capture: true });
    window.addEventListener('blur', _hideOpenAtlasTip);
    document.addEventListener('visibilitychange', _hideOpenAtlasTip);
  }

  const OLD_NIMBASA_GYM = 585;
  const atlasActiveVar: Record<string, string> = {};
  function getActiveMapPins(zid: number | string): GuideMapPin[] {
    const m = MAPS_META[String(zid)] as GuideMapMeta | undefined;
    if (!m) {
      return [];
    }
    const vk = atlasActiveVar[String(zid)] || String(zid);
    const pins = m.vp && m.vp[vk] ? m.vp[vk] : m.p || [];
    if (document.documentElement.dataset['edition'] !== 'unwritten') {
      return pins;
    }
    if (String(zid) === '427') {
      return pins.map((pin) =>
        pin.ea === 'gift-choice-unova-starter'
          ? { ...pin, l: aspertiaText(pin.l ?? ''), s: 'Bianca · Aspertia Lookout' }
          : pin,
      );
    }
    if (String(zid) !== '213') {
      return pins;
    }
    return pins.map((pin) =>
      pin.ea === 'static-643-0'
        ? {
            ...pin,
            l: 'Static: Reshiram (Lv 66) / Zekrom (Lv 66)',
            s: 'Dragonspiral Tower · Counterpart Dragon',
          }
        : pin,
    );
  }

  /** Index of this grotto among grotto pins in the zone (matches Appendix legend order). */

  /** True when a map pin should navigate like its legend row. */
  function atlasPinIsClickable(
    zid: number | string,
    idx: number,
    pin: GuideMapPin | undefined = getActiveMapPins(zid)[idx],
  ): boolean {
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

  function jumpToRouteGate(
    currentZid: number | string,
    gateZid: number | string,
    event?: { altKey?: boolean; shiftKey?: boolean } | Event | null,
  ): void {
    const openInterior = wantsGateInterior(event as MouseEvent | null | undefined);
    if (!coreReady) {
      ensureCoreLoaded()
        .then(() => {
          jumpToRouteGate(currentZid, gateZid, { altKey: openInterior, shiftKey: false });
        })
        .catch(() => {});
      return;
    }
    hideAtlasTip();
    const gate = resolveRouteGate(Number(currentZid), Number(gateZid), routeGateMaps);
    if (!gate || openInterior) {
      openInteriorMap(Number(gateZid));
      return;
    }
    closeAtlasZoom({ animate: false });
    scrollToMapTarget(gate.nextAnchor);
  }

  /**
   * Shared legend and map-marker navigation. Call from pin onclick and keep
   * destinations identical to Atlas Key rows (gifts, grottos, events, items...).
   */
  function jumpToAtlasPin(
    zid: number | string,
    idx: number | string,
    event?: { altKey?: boolean; shiftKey?: boolean } | Event | null,
  ): void {
    const modEv = event as { altKey?: boolean; shiftKey?: boolean } | null | undefined;
    const mods = { altKey: Boolean(modEv?.altKey), shiftKey: Boolean(modEv?.shiftKey) };
    if (!coreReady) {
      ensureCoreLoaded()
        .then(() => {
          jumpToAtlasPin(zid, idx, mods);
        })
        .catch(() => {});
      return;
    }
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
      ctx.modalShell.jumpToGuideAnchor(gift);
      return;
    }
    if (p.ea && p.k === 'event') {
      scrollToMapTarget(String(p.ea));
      return;
    }
    if ((p.k === 'interior' || p.k === 'warp') && p.iz) {
      jumpToRouteGate(zid, Number(p.iz), mods);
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
      ctx.modalDex.openStaticFromAtlasPin(zid, pi);
      return;
    }
    if (p.k === 'trade' && p.ea) {
      scrollToMapTarget(String(p.ea));
      return;
    }
    if (p.k === 'item' || p.k === 'hidden' || p.k === 'later' || p.k === 'postgame') {
      const ik = atlasPinItemKey(p);
      if (ik) {
        ctx.modalCatalog.openItemModal(ik);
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

  function buildAtlasPinsLayerHtml(zid: number | string, pinsList: ReadonlyArray<GuideMapPin>): string {
    const leaders: string[] = [];
    const mapMeta = MAPS_META[String(zid)];
    const pinsHtml = (pinsList || [])
      .map((p, idx) => {
        if (p.k === 'static' && document.documentElement.dataset['edition'] === 'unwritten') {
          const anchor = p.ea ?? '';
          const key = staticAnchorKey(anchor);
          const isAct3View = Boolean(
            document.querySelector(`section[id^="v3-a3-"][data-page-active] .v3-a3-zone-slot #zone-${zid}`),
          );
          const isCounterpartDragon = String(zid) === '213' && anchor.includes('static-643-0');
          if (
            (!isCounterpartDragon && firstJourneyEncounter(anchor)) ||
            isUnwrittenSuppressedStatic(anchor) ||
            (isAct3View && key && UNWRITTEN_POSTGAME_JOHTO_STATIC_KEYS.has(key))
          ) {
            return '';
          }
        }
        const warning = p.k === 'trainer' && battleTrainer(String(p.id))?.tough;
        const gate = resolveRouteGatePin(Number(zid), p, routeGateMaps);
        const { cls, inner, lbl, warpSpan, warpSpanStyle, pxS, pyS, ax, ay } = atlasPinPresentation(
          zid,
          p,
          mapMeta,
          Boolean(gate),
          Boolean(warning),
        );
        let clickAttr = '';
        const gateAttr = gate ? ` data-gate-zid="${gate.gateZid}" data-gate-next="${esc(gate.nextAnchor)}"` : '';
        const ik = atlasPinItemKey(p);
        if (atlasPinIsClickable(zid, idx, p)) {
          clickAttr =
            (ik && (p.k === 'item' || p.k === 'hidden' || p.k === 'later' || p.k === 'postgame')
              ? ` data-item-link="${esc(ik)}"`
              : '') + ` onclick="event.stopPropagation();jumpToAtlasPin(${zid},${idx},event)"`;
        }
        const pinBinding = resolveMapPinTracker(zid, idx, p);
        const colCls = isPinTrackerDone(pinBinding, TRK) ? ' collected' : '';
        const showLd = warpSpan ? false : p.ld === undefined ? Math.hypot(pxS - ax, pyS - ay) >= 1.1 : !!p.ld;
        const lk = p.k === 'static' || p.k === 'gift' ? 'special' : p.k === 'postgame' ? 'later' : p.k;
        let dotHtml = '';
        if (showLd) {
          leaders.push(
            `<g class="al-seg al-${lk}" data-pi="${idx}"><line class="al-bg" x1="${ax}" y1="${ay}" x2="${pxS}" y2="${pyS}" vector-effect="non-scaling-stroke"/><line class="al-fg" x1="${ax}" y1="${ay}" x2="${pxS}" y2="${pyS}" vector-effect="non-scaling-stroke"/></g>`,
          );
          dotHtml = `<span class="al-dot-pin al-${lk}" data-pi="${idx}" style="left:${ax}%;top:${ay}%"></span>`;
        }
        const pinAria = gate
          ? `${gate.gateTitle} to ${gate.nextTitle} (Alt / Shift+Click or hold to open gate interior)`
          : `${lbl || stripAtlasArrows(p.c || '') || 'Map marker'}${warning ? ' · ' + warning.label : ''}`;
        return (
          `${
            dotHtml
          }<div class="${cls}${colCls}" ${clickAttr ? `role="button" tabindex="0" data-keyboard-action` : ''} ${clickAttr || p.k === 'warp' ? `aria-label="${esc(pinAria)}"` : ''} data-pi="${idx}" data-ax="${ax}" data-ay="${ay}" data-lk="${lk}"${gateAttr} style="left:${pxS}%;top:${pyS}%${warpSpanStyle}" ` +
          `onmouseenter="showAtlasTip(event, pinTooltipHtml(getActiveMapPins('${zid}')[${idx}],${Number(zid)}))" ` +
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
  const atlasSizes = new WeakMap<Element, { width: number; height: number }>();
  const dirtyAtlasViewports = new Set<HTMLElement>();
  let _atlasResizing = false;
  let _atlasResizeEndTimer = 0;
  let _atlasFlushRaf = 0;
  let _atlasFlushTimer = 0;

  function _readAtlasViewport(vp: HTMLElement | null | undefined, force: boolean): AtlasViewportJob | null {
    if (!vp) {
      return null;
    }
    if (!vp.isConnected) {
      releaseViewport(vp);
      return null;
    }
    const W = vp.clientWidth;
    const H = vp.clientHeight;
    if (!atlasSizes.has(vp)) {
      atlasObserver.observe(vp);
    }
    const prev = atlasSizes.get(vp);
    if (!force && prev && prev.width === W && prev.height === H) {
      return null;
    }
    if (W < 40 || H < 40) {
      atlasSizes.set(vp, { width: W, height: H });
      return null;
    }
    if (_atlasResizing && !force) {
      const rect = vp.getBoundingClientRect();
      const vh = window.innerHeight || 900;
      if (rect.bottom < -200 || rect.top > vh + 200) {
        dirtyAtlasViewports.add(vp);
        return null;
      }
    }
    atlasSizes.set(vp, { width: W, height: H });
    const pins: HTMLElement[] = [];
    const markers: Array<{ x: number; y: number; width: number; height: number; warp: boolean }> = [];
    for (const el of vp.querySelectorAll<HTMLElement>('.atlas-pin')) {
      const w = el.offsetWidth;
      const h = el.offsetHeight;
      if (!w || !h) {
        continue;
      }
      pins.push(el);
      markers.push({
        x: (Number.parseFloat(el.dataset['ax'] || el.style.left) * W) / 100,
        y: (Number.parseFloat(el.dataset['ay'] || el.style.top) * H) / 100,
        width: w,
        height: h,
        warp: el.classList.contains('ap-warp'),
      });
    }
    const controls: Array<{ x: number; y: number; width: number; height: number }> = [];
    for (const el of vp.querySelectorAll<HTMLElement>('.atlas-layer-btn')) {
      const w = el.offsetWidth;
      if (!w) {
        continue;
      }
      const h = el.offsetHeight;
      controls.push({
        x: el.offsetLeft + w / 2,
        y: el.offsetTop + h / 2,
        width: w,
        height: h,
      });
    }
    return { vp, W, H, pins, markers, controls };
  }

  function _flushAtlasViewports(viewports: Iterable<HTMLElement>, force = false): void {
    // Phase 1: Pure DOM reads across all dirty viewports.
    const jobs: AtlasViewportJob[] = [];
    for (const vp of viewports) {
      const job = _readAtlasViewport(vp, force);
      if (job) {
        jobs.push(job);
      }
    }
    // Phase 2: Pure marker placement + DOM writes.
    for (const job of jobs) {
      _writeAtlasViewport(job);
    }
  }

  function _drainDirtyAtlasViewports(): void {
    if (dirtyAtlasViewports.size === 0) {
      return;
    }
    const batch = [...dirtyAtlasViewports];
    dirtyAtlasViewports.clear();
    _flushAtlasViewports(batch, false);
  }

  function _scheduleAtlasFlush(): void {
    if (_atlasResizing) {
      if (_atlasFlushRaf) {
        cancelAnimationFrame(_atlasFlushRaf);
        _atlasFlushRaf = 0;
      }
      if (_atlasFlushTimer) {
        clearTimeout(_atlasFlushTimer);
      }
      _atlasFlushTimer = window.setTimeout(() => {
        _atlasFlushTimer = 0;
        _drainDirtyAtlasViewports();
      }, 100);
      return;
    }
    if (_atlasFlushTimer) {
      clearTimeout(_atlasFlushTimer);
      _atlasFlushTimer = 0;
    }
    if (!_atlasFlushRaf) {
      _atlasFlushRaf = requestAnimationFrame(() => {
        _atlasFlushRaf = 0;
        _drainDirtyAtlasViewports();
      });
    }
  }

  const atlasObserver = new ResizeObserver((entries) => {
    let added = false;
    for (const { target } of entries) {
      if (!isHtmlElement(target)) {
        continue;
      }
      if (!target.isConnected) {
        releaseViewport(target);
        dirtyAtlasViewports.delete(target);
        continue;
      }
      dirtyAtlasViewports.add(target);
      added = true;
    }
    if (added) {
      _scheduleAtlasFlush();
    }
  });

  function layoutAtlasViewport(vp: HTMLElement | null | undefined): void {
    if (!vp) {
      return;
    }
    dirtyAtlasViewports.delete(vp);
    _flushAtlasViewports([vp], true);
  }
  function _refreshViewportPins(vp: HTMLElement | null | undefined, zid: number | string): void {
    if (!vp) {
      return;
    }
    vp.querySelectorAll('.atlas-pin, .atlas-leaders, .al-dot-pin').forEach((el) => el.remove());
    vp.insertAdjacentHTML('beforeend', replaceUiEmojis(buildAtlasPinsLayerHtml(zid, getActiveMapPins(zid))));
    requestAnimationFrame(() => {
      layoutAtlasViewport(vp);
    });
  }
  function setAtlasVariant(zid: number | string, vKey: string, btn?: HTMLElement | null): void {
    if (!coreReady) {
      ensureCoreLoaded()
        .then(() => {
          setAtlasVariant(zid, vKey, btn);
        })
        .catch(() => {});
      return;
    }
    const uri = getMapImg(vKey);
    if (!uri) {
      return;
    }
    atlasActiveVar[String(zid)] = String(vKey);
    // Swap only once the new floor is decoded, so the map never paints a blank frame.
    const next = new Image();
    next.src = uri;
    void next
      .decode()
      .catch(() => {})
      .then(() => {
        if (atlasActiveVar[String(zid)] === String(vKey)) {
          showAtlasVariant(zid, vKey, uri, btn);
        }
      });
  }
  function showAtlasVariant(zid: number | string, vKey: string, uri: string, btn?: HTMLElement | null): void {
    const m = MAPS_META[String(zid)];
    const hasVarPins = Boolean(m && m.vp);
    const card = document.getElementById(`zone-${zid}`);
    if (card) {
      const finish = prepareAtlasChange(card);
      const vp = card.querySelector<HTMLElement>('.atlas-viewport');
      const img = vp?.querySelector<HTMLImageElement>('img.atlas-img');
      if (img) {
        img.src = uri;
      }
      syncAtlasOptions(card, String(vKey));
      card
        .querySelectorAll<HTMLElement>('.ak-var-pane')
        .forEach((p) => p.classList.toggle('active', p.dataset['vk'] === String(vKey)));
      if (hasVarPins) {
        _refreshViewportPins(vp, zid);
      }
      finish?.();
    }
    const mb = document.querySelector<HTMLElement>('#atlas-modal-body');
    if (mb && mb.dataset['zid'] === String(zid)) {
      const mvp = mb.querySelector<HTMLElement>('.atlas-viewport');
      const mimg = mvp?.querySelector<HTMLImageElement>('img.atlas-img');
      if (mimg) {
        mimg.src = uri;
      }
      const amVars = document.querySelector('#atlas-modal-vars');
      if (amVars) {
        syncAtlasOptions(amVars, String(vKey));
      }
      if (btn?.closest?.('.atlas-modal-vars') && typeof btn.scrollIntoView === 'function') {
        btn.scrollIntoView({ behavior: scrollBehavior(), block: 'nearest', inline: 'nearest' });
      }
      if (hasVarPins) {
        _refreshViewportPins(mvp, zid);
      }
    }
  }

  function buildAtlasModalVarsHtml(zid: number | string): string {
    const m = MAPS_META[String(zid)];
    if (!m?.v || m.v.length <= 1) {
      return '';
    }
    const activeKey = atlasActiveVar[String(zid)] || String(zid);
    return `<span class="atlas-var-lbl"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-map"/></svg><span><span class="amv-lbl-long">Map </span>Variant:</span></span>${m.v
      .map((v) => atlasOptionHtml(v.l, v.k === activeKey, { kind: 'variant', zone: Number(zid), key: v.k }))
      .join('')}`;
  }

  function buildAtlasViewportHtml(zid: number | string, inline = false): string {
    const m = MAPS_META[String(zid)];
    if (!m) {
      return '';
    }
    const activeKey = atlasActiveVar[String(zid)] || String(zid);
    const src = getMapImg(activeKey) || getMapImg(m.ik || zid) || '';
    const pinsLayer = buildAtlasPinsLayerHtml(zid, getActiveMapPins(zid));
    const gymOverlay = buildGymOverlaySvgHtml(zid, m.w, m.h);
    const size = inline ? ` style="--mw:${m.w}px;--mar:${m.w / m.h}"` : '';
    return (
      `<div class="atlas-viewport" data-zid="${esc(String(zid))}"${size}>` +
      `<img class="atlas-img" ${inline ? `data-map="${zid}"` : 'fetchpriority="high"'} style="aspect-ratio:${m.w}/${m.h}" src="${src}" alt="${esc(m.t)}" width="${m.w}" height="${m.h}">${gymOverlay}${pinsLayer}</div>`
    );
  }

  const MAP_LAYER_KEY = STORAGE_KEYS.mapLayers;
  const MAP_LAYERS: ReadonlyArray<[string, string]> = [
    ['event', 'Events'],
    ['special', 'Static'],
    ['item', 'Items'],
    ['hidden', 'Hidden'],
    ['later', 'Later HM'],
    ['trainer', 'Trainers'],
    ['grotto', 'Grottos'],
    ['interior', 'Buildings'],
    ['warp', 'Exits'],
    ['gymroute', 'Gym Routes'],
  ];
  function _readMapLayers(): { hidden: string[]; labels: boolean } {
    try {
      const v = JSON.parse(readStored(MAP_LAYER_KEY) || '{}') as { hidden?: unknown; labels?: unknown };
      return {
        hidden: Array.isArray(v.hidden) ? v.hidden.filter((x): x is string => typeof x === 'string') : [],
        labels: Boolean(v.labels),
      };
    } catch {
      return { hidden: [], labels: false };
    }
  }
  function _applyMapLayers(st: { hidden: string[]; labels: boolean }): void {
    const root = document.documentElement;
    for (const [k] of MAP_LAYERS) {
      root.classList.toggle(`map-hide-${k}`, st.hidden.includes(k));
    }
    root.classList.toggle('map-show-labels', st.labels);
    appState.atlasLabels = st.labels;
  }
  function setMapLayer(kind: string, on: boolean): void {
    const st = _readMapLayers();
    if (kind === 'labels') {
      st.labels = !!on;
    } else {
      st.hidden = on ? st.hidden.filter((k) => k !== kind) : [...new Set([...st.hidden, kind])];
    }
    writeStored(MAP_LAYER_KEY, JSON.stringify(st));
    _applyMapLayers(st);
    if (kind !== 'labels') {
      _flushAtlasViewports(document.querySelectorAll<HTMLElement>('.atlas-viewport, [data-atlas-layout]'), true);
    }
  }
  function _mapLayerMenuHtml(): string {
    const st = _readMapLayers();
    return (
      `<div class="mlp-hdr">Show on maps</div>` +
      `<div class="mlp-grid">${MAP_LAYERS.map(([k, lbl]) => _mapLayerMenuRow(k, lbl, !st.hidden.includes(k))).join('')}</div>` +
      `<div class="mlp-sep"></div>` +
      `<div class="mlp-foot">${_mapLayerMenuRow('labels', 'Callouts', st.labels)}</div>`
    );
  }
  let _layerMenuBtn: HTMLElement | null = null;
  function closeMapLayerMenu(restoreFocus = false): void {
    const pop = document.getElementById('map-layer-pop');
    const wasOpen = Boolean(pop && !pop.hidden);
    if (pop) {
      pop.hidden = true;
    }
    const opener = _layerMenuBtn;
    _layerMenuBtn = null;
    document.querySelectorAll('.atlas-layer-btn.is-on').forEach((b) => {
      b.classList.remove('is-on');
      b.setAttribute('aria-expanded', 'false');
    });
    if (restoreFocus && wasOpen && opener?.isConnected) {
      opener.focus({ preventScroll: true });
    }
  }
  let layerMenuScrollY = 0;
  function openMapLayerMenu(btn: HTMLElement): void {
    let pop = document.getElementById('map-layer-pop');
    if (pop && !pop.hidden && btn.classList.contains('is-on')) {
      closeMapLayerMenu(true);
      return;
    }
    closeMapLayerMenu(false);
    if (!pop) {
      pop = document.createElement('div');
      pop.id = 'map-layer-pop';
      pop.className = 'map-layer-pop atlas-layer-menu';
      pop.tabIndex = -1;
      pop.setAttribute('role', 'dialog');
      pop.setAttribute('aria-label', 'Map layers');
      document.body.append(pop);
      document.addEventListener('click', (e) => {
        const p = document.getElementById('map-layer-pop');
        if (p && !p.hidden && (!isElement(e.target) || !e.target.closest('#map-layer-pop, .atlas-layer-btn'))) {
          closeMapLayerMenu(false);
        }
      });
      document.addEventListener(
        'keydown',
        (e) => {
          const p = document.getElementById('map-layer-pop');
          if (e.key === 'Escape' && p && !p.hidden) {
            e.preventDefault();
            e.stopPropagation();
            closeMapLayerMenu(true);
          }
        },
        true,
      );
      window.addEventListener('resize', () => closeMapLayerMenu(false), { passive: true });
      window.addEventListener(
        'scroll',
        (e) => {
          const activePop = document.getElementById('map-layer-pop');
          // A queued document scroll can arrive after the opening click.
          if (!activePop || activePop.hidden || (e.target === document && window.scrollY === layerMenuScrollY)) {
            return;
          }
          if (!(isElement(e.target) && e.target.closest('#map-layer-pop'))) {
            closeMapLayerMenu(false);
          }
        },
        { passive: true, capture: true },
      );
    }
    layerMenuScrollY = window.scrollY;
    _layerMenuBtn = btn;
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
    pop.focus({ preventScroll: true });
  }
  const layerControls = new WeakMap<Element, ReturnType<typeof mount>>();
  function releaseViewport(vp: Element) {
    atlasObserver.unobserve(vp);
    atlasSizes.delete(vp);
    const button = layerControls.get(vp);
    if (button) {
      layerControls.delete(vp);
      void unmount(button);
    }
  }
  const upgradeMapActions = (root: GuideDomRoot): void => {
    for (const action of root.querySelectorAll('.ak-row[onclick], .gp-choice-opt[onclick]')) {
      if (isHtmlElement(action) && !action.querySelector('a, button, input')) {
        enableKeyboardAction(action);
      }
    }
    root.querySelectorAll('.ak-row[onmouseenter^="hiZonePin"]:not([data-guide-jump])').forEach((row) => {
      const target = giftRowTarget(row.getAttribute('onmouseenter') || '');
      const title = row.querySelector('b');
      if (!target || !title || title.closest('a') || !isHtmlElement(row)) {
        return;
      }
      row.dataset['guideJump'] = target;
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
      if (!isHtmlAnchorElement(link) || link.dataset.warpBound) {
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
        if (typeof ctx.win.scrollToMapTarget === 'function') {
          ctx.win.scrollToMapTarget(id);
        } else if (typeof ctx.win.scrollToAnchor === 'function') {
          ctx.win.scrollToAnchor(id);
        }
      });
    });
  };

  // Long-press on any route gate marker (mobile touch or pointer hold) opens the gate interior map.
  (function initRouteGateLongPress() {
    const HOLD_MS = 420;
    const VISUAL_MS = 80;
    const MOVE_TOLERANCE_PX = 10;
    let activeHold: {
      el: Element;
      gateZid: number;
      pointerId: number;
      startX: number;
      startY: number;
      visualTimer: number;
      fireTimer: number;
    } | null = null;
    let suppressClickEl: Element | null = null;
    let suppressClickUntil = 0;

    function cancelHold() {
      if (!activeHold) {
        return;
      }
      clearTimeout(activeHold.visualTimer);
      clearTimeout(activeHold.fireTimer);
      activeHold.el.classList.remove('is-gate-holding');
      activeHold = null;
    }

    document.addEventListener(
      'pointerdown',
      (e) => {
        if (e.button > 0 || wantsGateInterior(e)) {
          return;
        }
        const target = isElement(e.target) ? e.target.closest('[data-gate-zid]') : null;
        if (!target || (isElement(e.target) && e.target.closest('.ak-gate-btn'))) {
          return;
        }
        const gateZid = Number(target.getAttribute('data-gate-zid'));
        if (!Number.isFinite(gateZid) || gateZid <= 0) {
          return;
        }
        cancelHold();
        const hold = {
          el: target,
          gateZid,
          pointerId: e.pointerId,
          startX: e.clientX,
          startY: e.clientY,
          visualTimer: window.setTimeout(() => {
            if (activeHold === hold) {
              target.classList.add('is-gate-holding');
            }
          }, VISUAL_MS),
          fireTimer: window.setTimeout(() => {
            if (activeHold !== hold) {
              return;
            }
            cancelHold();
            suppressClickEl = target;
            suppressClickUntil = performance.now() + 800;
            if (typeof navigator.vibrate === 'function') {
              try {
                navigator.vibrate(12);
              } catch {
                // Vibration may be blocked by user preferences.
              }
            }
            hideAtlasTip();
            openInteriorMap(gateZid);
          }, HOLD_MS),
        };
        activeHold = hold;
      },
      { passive: true },
    );

    document.addEventListener(
      'pointermove',
      (e) => {
        if (!activeHold || e.pointerId !== activeHold.pointerId) {
          return;
        }
        if (Math.hypot(e.clientX - activeHold.startX, e.clientY - activeHold.startY) > MOVE_TOLERANCE_PX) {
          cancelHold();
        }
      },
      { passive: true },
    );

    document.addEventListener('pointerup', cancelHold, { passive: true });
    document.addEventListener('pointercancel', cancelHold, { passive: true });
    window.addEventListener('scroll', cancelHold, { passive: true, capture: true });
    window.addEventListener('blur', cancelHold);

    document.addEventListener('contextmenu', (e) => {
      if (!isElement(e.target)) {
        return;
      }
      const target = e.target.closest('[data-gate-zid]');
      if (!target) {
        return;
      }
      if (activeHold?.el === target || (suppressClickEl === target && performance.now() < suppressClickUntil)) {
        e.preventDefault();
      }
    });

    document.addEventListener(
      'click',
      (e) => {
        if (!suppressClickEl) {
          return;
        }
        if (performance.now() >= suppressClickUntil) {
          suppressClickEl = null;
          suppressClickUntil = 0;
          return;
        }
        if (isNode(e.target) && suppressClickEl.contains(e.target)) {
          e.preventDefault();
          e.stopImmediatePropagation();
          suppressClickEl = null;
          suppressClickUntil = 0;
        }
      },
      { capture: true },
    );
  })();

  let _pendingRouteGateUpgrade = false;

  function _upgradeRouteGates(root: GuideDomRoot | null | undefined): void {
    if (!root?.querySelector('.atlas-viewport, .cm-node[onclick], .ak-row[onclick]')) {
      return;
    }
    if (!coreReady) {
      if (!_pendingRouteGateUpgrade) {
        _pendingRouteGateUpgrade = true;
        ensureCoreLoaded()
          .then(() => {
            if (_pendingRouteGateUpgrade) {
              _pendingRouteGateUpgrade = false;
              _upgradeRouteGates(document);
            }
          })
          .catch(() => {
            _pendingRouteGateUpgrade = false;
          });
      }
      return;
    }

    // 1. Standard atlas map pins (inline spreads & modal viewports)
    root.querySelectorAll('.atlas-viewport').forEach((vp) => {
      const zid = resolveViewportZid(vp);
      if (!zid) {
        return;
      }
      const pins = getActiveMapPins(zid);
      vp.querySelectorAll('.atlas-pin[data-pi]').forEach((pin) => {
        if (!isHtmlElement(pin)) {
          return;
        }
        const pi = Number(pin.dataset['pi']);
        const info = pins[pi];
        const gate = resolveRouteGatePin(Number(zid), info, routeGateMaps);
        if (!gate || !info) {
          return;
        }
        upgradeRouteGatePinToArrow(pin, info, zid, MAPS_META[zid], vp, pi);
        pin.dataset['gateZid'] = String(gate.gateZid);
        pin.dataset['gateNext'] = gate.nextAnchor;
        pin.setAttribute('onclick', `event.stopPropagation();jumpToAtlasPin(${Number(zid)},${pi},event)`);
        pin.setAttribute(
          'onmouseenter',
          `showAtlasTip(event,pinTooltipHtml(getActiveMapPins('${zid}')[${pi}],${Number(zid)}))`,
        );
        pin.setAttribute(
          'aria-label',
          `${gate.gateTitle} to ${gate.nextTitle} (Alt / Shift+Click or hold to open gate interior)`,
        );
        enableKeyboardAction(pin);
      });
    });

    // 2. Castelia City SVG gate nodes (Route 4 Gate, Skyarrow Bridge Gate)
    root.querySelectorAll('.cm-node[onclick*="openInteriorMap("]').forEach((node) => {
      const oc = node.getAttribute('onclick') || '';
      const m = oc.match(/openInteriorMap\((\d+)\)/);
      if (!m) {
        return;
      }
      const gate = resolveRouteGate(32, Number(m[1]), routeGateMaps);
      if (!gate) {
        return;
      }
      node.setAttribute('data-gate-zid', String(gate.gateZid));
      node.setAttribute('data-gate-next', gate.nextAnchor);
      node.setAttribute('onclick', `jumpToRouteGate(32,${gate.gateZid},event)`);
      node.setAttribute('onmouseenter', `showAtlasTip(event,routeGateTooltipHtml(32,${gate.gateZid}))`);
      node.setAttribute('onmousemove', 'moveAtlasTip(event)');
      node.setAttribute('onmouseleave', 'hideAtlasTip()');
      node.setAttribute(
        'aria-label',
        `${gate.gateTitle} to ${gate.nextTitle} (Alt / Shift+Click or hold to open gate interior)`,
      );
    });

    // 3. Atlas Key legend rows pointing to route gates
    root.querySelectorAll('.ak-row[onclick]:not([data-gate-upgraded])').forEach((row) => {
      const oc = row.getAttribute('onclick') || '';
      const currentZid = _resolveRowZoneId(row);
      if (!currentZid) {
        return;
      }
      let gate: ReturnType<typeof resolveRouteGate> = null;
      const intMatch = oc.match(/openInteriorMap\((\d+)\)/);
      if (intMatch) {
        gate = resolveRouteGate(Number(currentZid), Number(intMatch[1]), routeGateMaps);
      } else {
        const pinMatch = oc.match(/jumpToAtlasPin\((\d+)\s*,\s*(\d+)/);
        if (pinMatch?.[1] && pinMatch[2]) {
          const pin = getActiveMapPins(pinMatch[1])[Number(pinMatch[2])];
          gate = resolveRouteGatePin(Number(pinMatch[1]), pin, routeGateMaps);
        }
      }
      if (gate) {
        _upgradeRouteGateRow(row, currentZid, gate);
      }
    });
  }

  let _scoutHydrateQueued = false;

  function _queueBossScoutingHydrate(): void {
    if (_scoutHydrateQueued) {
      return;
    }
    _scoutHydrateQueued = true;
    Promise.all([ensureCoreLoaded(), ensureDexIndexLoaded(), ensureTrMonsLoaded()])
      .then(() => {
        _scoutHydrateQueued = false;
        _flushPendingBossScouting();
      })
      .catch(() => {
        _scoutHydrateQueued = false;
      });
  }

  function _flushPendingBossScouting(): void {
    const pending = document.querySelectorAll<HTMLElement>('.ed-scouting-bar[data-ed-scout-pending="1"]');
    const pendingPanels = document.querySelectorAll<HTMLElement>('.ed-boss-scouting-panel[data-ed-scout-pending="1"]');
    if (pending.length === 0 && pendingPanels.length === 0) {
      return;
    }
    const ready = coreReady && (dexIdxReady || dexReady) && trMonsReady;
    if (!ready) {
      _queueBossScoutingHydrate();
      return;
    }
    const rawDiff = document.documentElement.dataset['diff'];
    const activeDiff: Difficulty = rawDiff === 'easy' || rawDiff === 'challenge' ? rawDiff : 'normal';
    const ctx = _editorialScoutingCtx(true, activeDiff);
    pending.forEach((bar) => {
      // Zero-CLS guard: never asynchronously mutate a bar strictly above the viewport.
      const rect = bar.getBoundingClientRect();
      if (rect.bottom <= 0) {
        return;
      }
      const tidStr = bar.dataset['edScoutTid'] || '';
      if (!tidStr) {
        return;
      }
      const paneMode: 'normal' | 'challenge' = bar.dataset['edScoutPane'] === 'challenge' ? 'challenge' : 'normal';
      bar.innerHTML = _buildBossScoutingInnerHtml(tidStr, paneMode, activeDiff, true);
      delete bar.dataset['edScoutPending'];
    });
    pendingPanels.forEach((panel) => {
      const tidStr =
        activeDiff === 'challenge' && panel.dataset['edScoutChalTid']
          ? panel.dataset['edScoutChalTid']
          : panel.dataset['edScoutTid'] || '';
      if (!tidStr) {
        return;
      }
      const paneMode: 'normal' | 'challenge' = activeDiff === 'challenge' ? 'challenge' : 'normal';
      panel.innerHTML = buildBossScoutingPanelHtml(tidStr, paneMode, ctx);
      delete panel.dataset['edScoutPending'];
    });
  }

  function _upgradeEditorialSpreads(root: GuideDomRoot | null | undefined): void {
    const dataReady = coreReady && (dexIdxReady || dexReady) && trMonsReady;
    const result = upgradeEditorialSpreads(root, _editorialScoutingCtx(dataReady));
    if (result.hasPendingScout) {
      _queueBossScoutingHydrate();
    }
  }

  let _pendingGymOverlaySync = false;

  function _syncGymOverlaysInRoot(root: GuideDomRoot | null | undefined): void {
    if (!root?.querySelector('.atlas-viewport')) {
      return;
    }
    if (!coreReady) {
      if (!_pendingGymOverlaySync) {
        _pendingGymOverlaySync = true;
        ensureCoreLoaded()
          .then(() => {
            _pendingGymOverlaySync = false;
            _syncGymOverlaysInRoot(document);
          })
          .catch(() => {
            _pendingGymOverlaySync = false;
          });
      }
      return;
    }
    root.querySelectorAll<HTMLElement>('.atlas-viewport').forEach((vp) => {
      if (vp.closest('#atlas-modal')) {
        return;
      }
      const zidStr = resolveViewportZid(vp);
      const zid = Number(zidStr);
      if (!zid) {
        return;
      }
      const isGym = hasGymOverlay(zid);
      const meta = MAPS_META[zidStr];
      if (!meta) {
        return;
      }
      // Inject SVG connection overlay right after the base map image if missing (e.g., static HTML #zone-585)
      if (isGym && !vp.querySelector(':scope > .gym-conn-svg')) {
        const imgEl = vp.querySelector('img.atlas-img');
        const svgHtml = buildGymOverlaySvgHtml(zid, meta.w, meta.h);
        if (imgEl && svgHtml) {
          imgEl.insertAdjacentHTML('afterend', svgHtml);
        }
      }
      // Sync newly added trainer pins into static-HTML spreads (like #zone-585 Old Nimbasa Gym)
      const activePins = getActiveMapPins(zidStr);
      const renderedPins = vp.querySelectorAll(':scope > .atlas-pin').length;
      if (activePins.length > renderedPins) {
        vp.querySelectorAll(':scope > .atlas-pin, :scope > .al-dot-pin, :scope > svg.atlas-leaders').forEach((n) =>
          n.remove(),
        );
        const layerBtn = vp.querySelector(':scope > .atlas-layer-btn');
        const pinsHtml = replaceUiEmojis(buildAtlasPinsLayerHtml(zid, activePins));
        if (layerBtn) {
          layerBtn.insertAdjacentHTML('beforebegin', pinsHtml);
        } else {
          vp.insertAdjacentHTML('beforeend', pinsHtml);
        }
        vp.querySelectorAll<HTMLElement>(':scope > .atlas-pin.ap-warp[data-pi]').forEach((pin) => {
          const pi = Number(pin.dataset['pi']);
          const info = activePins[pi];
          const isGatePin = pin.classList.contains('ap-gate');
          const full = info?.l || pin.getAttribute('aria-label') || pin.textContent || '';
          const warpSpan = resolveWarpSpanGeometry(zid, info, meta, isGatePin);
          if (warpSpan) {
            applyWarpSpanClassesAndStyle(pin, warpSpan, meta);
          }
          if (!isGatePin) {
            pin.setAttribute('aria-label', stripAtlasArrows(full) || 'Exit');
          }
          const rx = warpSpan ? warpSpan.ax : Number(pin.dataset['ax'] ?? info?.ax ?? info?.x);
          const ry = warpSpan ? warpSpan.ay : Number(pin.dataset['ay'] ?? info?.ay ?? info?.y);
          pin.innerHTML = isGatePin
            ? renderGateArrowHtml(rx, ry, warpSpan, meta)
            : renderWarpArrowHtml(rx, ry, full, warpSpan, meta);
        });
        vp.querySelectorAll<HTMLElement>(':scope > .atlas-pin[data-pi]').forEach((pin) => {
          const pi = Number(pin.dataset['pi']);
          const info = activePins[pi];
          if (!atlasPinIsClickable(zidStr, pi, info) || !info) {
            return;
          }
          pin.setAttribute('onclick', `event.stopPropagation();jumpToAtlasPin(${zid},${pi},event)`);
          pin.setAttribute('role', 'button');
          pin.setAttribute('tabindex', '0');
          pin.setAttribute('data-keyboard-action', '');
          pin.setAttribute('aria-label', stripAtlasArrows(info.l || pin.textContent || '') || 'Map marker');
          enableKeyboardAction(pin);
        });
        const card = vp.closest<HTMLElement>('.route-spread');
        const keyEl = card?.querySelector<HTMLElement>('.atlas-key');
        const selector = isGym ? '[data-gym-synced-trainers]' : '.ak-row .ap-warp, [data-synced-warps]';
        if (card && keyEl && !keyEl.querySelector(selector)) {
          const tone = isGym ? 'trainer' : 'warp';
          const entries: AtlasKeyEntry[] = [];
          activePins.forEach((pin, index) => {
            if (pin.k !== tone) {
              return;
            }
            entries.push({
              tone,
              ...(isGym && pin.id ? { track: trainerProgressEntry(pin.id).key, mapPin: `${zid}:${index}` } : null),
              key: String(index),
              code: pin.c ?? '',
              label: stripAtlasArrows(cleanPin(pin.l || '')),
              detail: isGym ? [pin.f || 'SINGLE', pin.t].filter(Boolean).join(' · ') : undefined,
              highlight: (active) => hiZonePin(zid, index, active),
              activate: atlasPinIsClickable(zid, index, pin) ? (event) => jumpToAtlasPin(zid, index, event) : undefined,
            });
          });
          if (entries.length) {
            const host = document.createElement('div');
            host.style.display = 'contents';
            host.setAttribute(isGym ? 'data-gym-synced-trainers' : 'data-synced-warps', '1');
            atlasSections.set(host, { kind: tone, entries });
            if (isGym) {
              keyEl.prepend(host);
              const chips = card.querySelector('.rs-chips');
              if (chips && !chips.querySelector('.mt-tr')) {
                chips.insertAdjacentHTML('afterbegin', `<span class="mt-c mt-tr">⚔${entries.length}</span>`);
              }
            } else {
              keyEl.append(host);
            }
          }
        }
        layoutAtlasViewport(vp);
      }
      // Inject inline Track / Connection Legend strip directly below the viewport
      if (isGym) {
        const stageCol = vp.closest<HTMLElement>('.atlas-stage-col');
        if (stageCol && !stageCol.querySelector(':scope > .gym-legend')) {
          const legHtml = buildGymLegendHtml(zid);
          if (legHtml) {
            vp.insertAdjacentHTML('afterend', legHtml);
          }
        }
      }
    });
    bindGymOverlayInteractions(root);
  }

  /** Build-time atlas markup: drop the inline layer pills + jump bar; give each map its layers button */
  function _upgradeAtlasChrome(root: GuideDomRoot | null | undefined): void {
    if (!root?.querySelectorAll) {
      return;
    }
    _upgradeEditorialSpreads(root);
    upgradeEncounterMoves(root);
    upgradeStaticRoutes(root, renderStaticCard).catch(() => {
      /* Atlas key wiring is best-effort; map pins still jump via jumpToAtlasPin. */
    });
    // Older guide packs describe a direct climb and miss the return to 1F.
    const directions = root.querySelector('#zone-32 .cp-gym .cp-steps');
    if (directions && !directions.querySelector('a[href="#zone-29"]')) {
      directions.innerHTML =
        '<li>Ride the middle cocoon to 2F, then take the right one to 3F.</li><li>Jack’s cocoon drops you back to 1F. Enter Gary’s cocoon from the right, then the west cocoon from the left.</li><li><a href="#zone-29" class="ak-link">Follow the five rides to Burgh</a></li>';
    }
    _upgradeRouteGates(root);
    upgradeMapActions(root);
    root.querySelectorAll('.atlas-filters, .atlas-jumpbar').forEach((el) => el.remove());
    root.querySelectorAll('.atlas-viewport').forEach((vp) => {
      if (vp.closest('#atlas-modal') || vp.querySelector(':scope > .atlas-layer-btn')) {
        return;
      }
      const zid = resolveViewportZid(vp);
      const pins = getActiveMapPins(zid);
      if (Number(zid) === OLD_NIMBASA_GYM) {
        vp.removeAttribute('onclick');
        vp.removeAttribute('title');
      }
      if (!vp.hasAttribute('onclick')) {
        vp.classList.add('cursor-default!');
      }
      if (vp.hasAttribute('onclick')) {
        vp.insertAdjacentHTML(
          'afterbegin',
          '<button type="button" class="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-background focus:text-foreground focus:p-2">Zoom map</button>',
        );
      }
      vp.querySelectorAll('.atlas-pin[data-pi]').forEach((pin) => {
        if (!isHtmlElement(pin)) {
          return;
        }
        const pi = Number(pin.dataset['pi']);
        const info = pins[pi];
        if (pin.classList.contains('ap-warp')) {
          const full = info?.l || pin.getAttribute('aria-label') || pin.textContent || '';
          pin.setAttribute('aria-label', stripAtlasArrows(full) || 'Exit');
          const fallbackX = Number(pin.dataset['ax'] ?? Number.parseFloat(pin.style.left)) || 0;
          const fallbackY = Number(pin.dataset['ay'] ?? Number.parseFloat(pin.style.top)) || 0;
          const warpPin: GuideMapPin = info ?? {
            k: 'warp',
            x: fallbackX,
            y: fallbackY,
            ax: fallbackX,
            ay: fallbackY,
            l: full,
          };
          const warpSpan = resolveWarpSpanGeometry(zid, warpPin, MAPS_META[zid]);
          if (warpSpan) {
            applyWarpSpanClassesAndStyle(pin, warpSpan, MAPS_META[zid]);
            vp.querySelector(`.al-dot-pin[data-pi="${pi}"]`)?.remove();
            vp.querySelector(`g.al-seg[data-pi="${pi}"]`)?.remove();
          }
          pin.innerHTML = renderWarpArrowHtml(
            warpSpan ? warpSpan.ax : Number(pin.dataset['ax'] ?? info?.ax ?? info?.x),
            warpSpan ? warpSpan.ay : Number(pin.dataset['ay'] ?? info?.ay ?? info?.y),
            full,
            warpSpan,
            MAPS_META[zid],
          );
        }
        if (!atlasPinIsClickable(zid, pi, info) || !info) {
          return;
        }
        const ik = atlasPinItemKey(info);
        if (ik && (info.k === 'item' || info.k === 'hidden' || info.k === 'later' || info.k === 'postgame')) {
          pin.setAttribute('data-item-link', ik);
        }
        const gate = resolveRouteGatePin(Number(zid), info, routeGateMaps);
        if (gate) {
          upgradeRouteGatePinToArrow(pin, info, zid, MAPS_META[zid], vp, pi);
          pin.dataset['gateZid'] = String(gate.gateZid);
          pin.dataset['gateNext'] = gate.nextAnchor;
          pin.setAttribute(
            'onmouseenter',
            `showAtlasTip(event,pinTooltipHtml(getActiveMapPins('${zid}')[${pi}],${Number(zid)}))`,
          );
        }
        // Same destination path as Atlas Key legend rows (including Hidden Grottos).
        pin.setAttribute('onclick', `event.stopPropagation();jumpToAtlasPin(${Number(zid)},${pi},event)`);
        pin.setAttribute('role', 'button');
        pin.setAttribute('tabindex', '0');
        pin.setAttribute('data-keyboard-action', '');
        pin.setAttribute(
          'aria-label',
          gate
            ? `${gate.gateTitle} to ${gate.nextTitle} (Alt / Shift+Click or hold to open gate interior)`
            : stripAtlasArrows(info?.l || pin.textContent || '') || 'Map marker',
        );
        enableKeyboardAction(pin);
      });
      layerControls.set(vp, mount(AtlasLayerButton, { target: vp }));
      atlasObserver.observe(vp);
    });
    _syncGymOverlaysInRoot(root);
    _syncLivePlayerPins();
  }

  let _boundsFetchStarted = false;
  let _lastFollowedAtlasKey = '';
  let _liveUnsub: (() => void) | null = null;
  let _peersUnsub: (() => void) | null = null;

  /**
   * Per-session frame-locked pin & trail animation registry (`'self'` + each peer session ID).
   * Every session's dot and trail tip render from the exact same rAF coordinate so trails never
   * lead ahead of indicators and turns follow 90° corners.
   */
  const _sessionAnims = new Map<string, SessionAnim>([['self', _createSessionAnim()]]);
  let _liveRafId = 0;
  let _lastFadePaintMs = 0;

  interface RenderSessionDesc {
    readonly sid: string;
    readonly zoneId: number | null;
    readonly zoneName: string;
    readonly label: string;
    readonly color?: string;
    readonly connected: boolean;
    readonly pos: LiveWorldPosition | null;
  }

  function _getRenderSessions(loc: LiveLocationState, peers: ReadonlyArray<LivePeerSession>): Array<RenderSessionDesc> {
    const out: Array<RenderSessionDesc> = [
      {
        sid: 'self',
        zoneId: loc.zoneId,
        zoneName: loc.zoneName,
        label: loc.label || 'You',
        connected: loc.connected,
        pos: loc.pos,
      },
    ];
    for (const peer of peers) {
      out.push({
        sid: peer.id,
        zoneId: peer.zoneId,
        zoneName: peer.zoneName,
        label: peer.label || peer.host,
        color: peer.color,
        connected: peer.connected,
        pos: peer.pos,
      });
    }
    return out;
  }

  function _renderLivePinsFrame(loc: LiveLocationState, peers: ReadonlyArray<LivePeerSession>, wallNow: number): void {
    const bounds = getMapBoundsSync();
    if (!bounds) {
      return;
    }

    const sessions = _getRenderSessions(loc, peers);
    const activeSids = new Set(sessions.map((s) => s.sid));

    const pinDataBySid = new Map<
      string,
      {
        desc: RenderSessionDesc;
        byKey: Map<string, ReturnType<typeof findLiveAtlasMatches>[number]['point']>;
        angle: number | null;
        trailByKey: Map<string, { segments: Array<Array<ProjectedTrailPoint>>; isCurrentZone: boolean }>;
      }
    >();

    for (const desc of sessions) {
      const anim = _sessionAnims.get(desc.sid);
      const displayPos = anim && anim.zoneId === desc.zoneId ? anim.cur : desc.pos;
      const matches = findLiveAtlasMatches(desc.zoneId, displayPos, bounds);
      const byKey = new Map(matches.map((m) => [m.mapKey, m.point] as const));
      const angle = facingAngleDeg(displayPos?.facing);
      const trailByKey = new Map<string, { segments: Array<Array<ProjectedTrailPoint>>; isCurrentZone: boolean }>();

      if (anim) {
        for (const [zidStr, trailPts] of Object.entries(anim.visualTrail)) {
          if (!trailPts || trailPts.length === 0) {
            continue;
          }
          const mapKeys = bounds.byZone[zidStr];
          if (!mapKeys || mapKeys.length === 0) {
            continue;
          }
          const isCurrentZone = desc.zoneId !== null && String(desc.zoneId) === zidStr;
          const tipPos = isCurrentZone ? displayPos : null;
          for (const mapKey of mapKeys) {
            const b = bounds.maps[mapKey];
            if (!b) {
              continue;
            }
            const segments = projectLiveTrailForMap(b, trailPts, tipPos, wallNow);
            if (segments.length > 0) {
              trailByKey.set(mapKey, { segments, isCurrentZone });
            }
          }
        }
      }

      pinDataBySid.set(desc.sid, { desc, byKey, angle, trailByKey });
    }

    document.querySelectorAll<HTMLElement>('.atlas-viewport').forEach((vp) => {
      const key = _viewportMapKey(vp);
      // Remove pins & trails belonging to removed peer sessions
      vp.querySelectorAll<HTMLElement>(':scope > .atlas-player-pin').forEach((el) => {
        const sid = el.dataset['sid'] || 'self';
        if (!activeSids.has(sid)) {
          el.remove();
        }
      });
      vp.querySelectorAll<SVGSVGElement>(':scope > svg.atlas-player-trail').forEach((el) => {
        const sid = el.dataset['sid'] || 'self';
        if (!activeSids.has(sid)) {
          el.remove();
        }
      });

      for (const [sid, data] of pinDataBySid) {
        const trailEntry = key ? data.trailByKey.get(key) : undefined;
        _updateViewportTrail(
          vp,
          sid,
          trailEntry?.segments ?? [],
          data.desc.connected,
          trailEntry?.isCurrentZone ?? false,
          wallNow,
          data.desc.color,
        );

        const pt = key ? data.byKey.get(key) : undefined;
        let pin = [...vp.querySelectorAll<HTMLElement>(':scope > .atlas-player-pin')].find(
          (el) => (el.dataset['sid'] || 'self') === sid,
        );
        if (!pt || !pt.inBounds) {
          pin?.remove();
          continue;
        }
        if (!pin) {
          pin = document.createElement('div');
          pin.className = sid === 'self' ? 'atlas-player-pin' : 'atlas-player-pin is-peer';
          pin.dataset['sid'] = sid;
          pin.setAttribute('role', 'img');
          pin.innerHTML =
            '<span class="app-pulse" aria-hidden="true"></span>' +
            '<span class="app-dot" aria-hidden="true"></span>' +
            '<span class="app-dir" aria-hidden="true"></span>' +
            (sid !== 'self' ? '<span class="app-tag" aria-hidden="true"></span>' : '');
          vp.append(pin);
        }
        pin.classList.toggle('is-live', data.desc.connected);
        if (data.desc.color) {
          pin.style.setProperty('--pin-color', data.desc.color);
        } else {
          pin.style.removeProperty('--pin-color');
        }
        pin.style.left = `${pt.clampedX.toFixed(3)}%`;
        pin.style.top = `${pt.clampedY.toFixed(3)}%`;
        const dirEl = pin.querySelector<HTMLElement>('.app-dir');
        if (dirEl) {
          if (data.angle !== null) {
            dirEl.hidden = false;
            dirEl.style.transform = `translate(-50%, -50%) rotate(${data.angle}deg)`;
          } else {
            dirEl.hidden = true;
          }
        }
        const tagEl = pin.querySelector<HTMLElement>('.app-tag');
        if (tagEl && tagEl.textContent !== data.desc.label) {
          tagEl.textContent = data.desc.label;
        }
        const zLbl =
          data.desc.zoneName || MAPS_META[key]?.t || (data.desc.zoneId !== null ? `Zone #${data.desc.zoneId}` : 'Zone');
        const prefix =
          sid === 'self'
            ? data.desc.connected
              ? 'You are here (Live)'
              : 'Saved location'
            : `${data.desc.label} (${data.desc.connected ? 'Live' : 'Offline'})`;
        const tip = `${prefix} · ${zLbl} (${pt.tileX}, ${pt.tileZ})`;
        pin.title = tip;
        pin.setAttribute('aria-label', tip);
      }
    });
  }

  function _stepLiveAnim(perfNow: number): void {
    _liveRafId = 0;
    const loc = getLiveLocationSnapshot();
    const peers = getLivePeersSnapshot();
    const wallNow = Date.now();

    let anyMoving = false;
    let anyTrail = false;
    for (const anim of _sessionAnims.values()) {
      if (_stepSessionAnim(anim, perfNow, wallNow)) {
        anyMoving = true;
      }
      if (_pruneSessionTrail(anim, wallNow)) {
        anyTrail = true;
      }
    }

    if (anyMoving || perfNow - _lastFadePaintMs >= 50 || !anyTrail) {
      _renderLivePinsFrame(loc, peers, wallNow);
      _lastFadePaintMs = perfNow;
    }

    if (anyMoving || anyTrail) {
      _scheduleLiveAnim();
    }
  }

  function _scheduleLiveAnim(): void {
    if (_liveRafId || typeof requestAnimationFrame !== 'function') {
      return;
    }
    _liveRafId = requestAnimationFrame(_stepLiveAnim);
  }

  function _syncLivePlayerPins(
    loc: LiveLocationState = getLiveLocationSnapshot(),
    peers: ReadonlyArray<LivePeerSession> = getLivePeersSnapshot(),
  ): void {
    if (typeof document === 'undefined') {
      return;
    }
    const wallNow = Date.now();
    const perfNow = typeof performance !== 'undefined' ? performance.now() : wallNow;

    const validSids = new Set<string>(['self']);
    const selfAnim = _sessionAnims.get('self') ?? _createSessionAnim();
    _sessionAnims.set('self', selfAnim);
    _syncSessionAnimTarget(selfAnim, loc.zoneId, loc.pos, loc.trailByZone, wallNow, perfNow);

    for (const peer of peers) {
      validSids.add(peer.id);
      let anim = _sessionAnims.get(peer.id);
      if (!anim) {
        anim = _createSessionAnim();
        _sessionAnims.set(peer.id, anim);
      }
      _syncSessionAnimTarget(anim, peer.zoneId, peer.pos, peer.trailByZone, wallNow, perfNow);
    }
    for (const sid of _sessionAnims.keys()) {
      if (!validSids.has(sid)) {
        _sessionAnims.delete(sid);
      }
    }

    let anyActive = false;
    let anyTrail = Object.keys(loc.trailByZone).length > 0;
    for (const anim of _sessionAnims.values()) {
      if (anim.active) {
        anyActive = true;
      }
      if (_pruneSessionTrail(anim, wallNow)) {
        anyTrail = true;
      }
    }
    const anyPos = Boolean(loc.pos) || peers.some((p) => Boolean(p.pos));

    const bounds = getMapBoundsSync();
    if ((anyPos || anyTrail) && !bounds) {
      if (!_boundsFetchStarted) {
        _boundsFetchStarted = true;
        void ensureMapBoundsLoaded()
          .then(() => {
            _syncLivePlayerPins();
          })
          .catch(() => {
            _boundsFetchStarted = false;
          });
      }
      return;
    }

    _renderLivePinsFrame(loc, peers, wallNow);
    _lastFadePaintMs = perfNow;
    if (anyActive || anyTrail) {
      _scheduleLiveAnim();
    }

    // Follow primary player across zones / interiors while AtlasModal is open and Auto-Follow is ON.
    const modal = document.getElementById('atlas-modal');
    const mb = document.querySelector<HTMLElement>('#atlas-modal-body');
    if (isModalOpen(modal) && mb && loc.connected && loc.zoneId !== null) {
      const currentModalKey = mb.dataset['zid'] || '';
      const primaryKey = pickPrimaryAtlasMapKey(loc.zoneId, loc.pos, bounds, MAPS_META);
      const autoFollow = _readAutoFollow();
      if (primaryKey) {
        if (primaryKey === currentModalKey) {
          _lastFollowedAtlasKey = primaryKey;
        } else if (autoFollow && _lastFollowedAtlasKey && _lastFollowedAtlasKey === currentModalKey) {
          _lastFollowedAtlasKey = primaryKey;
          const meta = MAPS_META[primaryKey];
          if (meta?.int) {
            openInteriorMap(Number(primaryKey));
          } else if (meta) {
            openAtlasZoomByZid(Number(primaryKey), '');
          }
        }
      }
    }
  }

  let _azBaseW = 900;
  let _azScale = 1;
  const _azFitScale = 1;

  function _syncAtlasZoomBtns(): void {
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

  function _applyAtlasZoom(scale: number, pointer?: { clientX: number; clientY: number }): void {
    const mb = document.querySelector<HTMLElement>('#atlas-modal-body');
    if (!mb) {
      return;
    }
    const vp = mb.querySelector<HTMLElement>('.atlas-viewport');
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
      pctEl.textContent = `${Math.round(_azScale * 100)}%`;
    }
    _syncAtlasZoomBtns();
    layoutAtlasViewport(vp);
    // Commit the scroll position with the resize, before the next wheel event.
    const after = vp.getBoundingClientRect();
    mb.scrollLeft += after.left + rx * after.width - x;
    mb.scrollTop += after.top + ry * after.height - y;
  }

  function stepAtlasZoom(delta: number): void {
    _applyAtlasZoom(_azScale + delta);
  }
  function setAtlasZoomPct(s: number): void {
    _applyAtlasZoom(s);
  }
  function fitAtlasZoom(): void {
    const body = document.querySelector<HTMLElement>('#atlas-modal-body');
    const viewport = body?.querySelector<HTMLElement>('.atlas-viewport');
    const image = viewport?.querySelector<HTMLImageElement>('img.atlas-img');
    const map = body?.dataset['zid']
      ? MAPS_META[body.dataset['zid']]
      : { w: image?.naturalWidth, h: image?.naturalHeight };
    if (!body || !viewport || !map?.w || !map.h) {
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
  function toggleModalAtlasLabels(): void {
    setMapLayer('labels', !_readMapLayers().labels);
  }

  let dismissAtlas: (() => void) | undefined;
  let releaseScene: (() => void) | undefined;
  function clearScene() {
    releaseScene?.();
    releaseScene = undefined;
  }
  function presentAtlas(modal: HTMLElement, mb: HTMLElement, box?: HTMLElement | null, pin?: HTMLElement | null) {
    modal.className = 'atlas-modal is-open';
    if (isHtmlDialogElement(modal) && !modal.open) {
      dismissAtlas = showGuideDialog(modal);
    }
    if (box) {
      ['event', 'special', 'trainer', 'item', 'hidden', 'later', 'grotto', 'warp'].forEach((k) => {
        if (box.classList.contains(`hide-${k}`)) {
          modal.classList.add(`hide-${k}`);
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
  const openAtlasScene: AtlasController['openAtlasScene'] = (title, subtitle, render) => {
    const modal = document.getElementById('atlas-modal');
    const mb = document.getElementById('atlas-modal-body');
    const variants = document.getElementById('atlas-modal-vars');
    if (!modal || !mb || !variants) {
      return;
    }
    clearScene();
    _setAtlasInteriorMode(false);
    document.getElementById('atlas-modal-ttl')?.replaceChildren(title);
    document.getElementById('atlas-modal-sub')?.replaceChildren(subtitle);
    delete mb.dataset['zid'];
    mb.replaceChildren();
    variants.replaceChildren();
    releaseScene = render(mb, variants);
    variants.hidden = !variants.childElementCount;
    variants.scrollLeft = 0;
    presentAtlas(modal, mb);
  };
  function openAtlasZoomByZid(zid: number | string, chId?: string, grottoId?: number): void {
    if (!coreReady) {
      ensureCoreLoaded()
        .then(() => {
          openAtlasZoomByZid(zid, chId, grottoId);
        })
        .catch(() => {});
      return;
    }
    const box = chId ? document.getElementById(`atlas-${chId}`) : null;
    const m = MAPS_META[String(zid)];
    if (!m) {
      return;
    }
    if (navigateToGymLayout(Number(zid), m)) {
      return;
    }
    const modal = document.getElementById('atlas-modal');
    const mb = document.getElementById('atlas-modal-body');
    if (!modal || !mb) {
      return;
    }
    clearScene();
    _setAtlasInteriorMode(false);
    const amTtl = document.getElementById('atlas-modal-ttl');
    if (amTtl) {
      amTtl.textContent = m.t || 'Map Zoom';
    }
    const amSub = document.getElementById('atlas-modal-sub');
    if (amSub) {
      amSub.textContent = m.s || '';
    }
    const amVars = document.getElementById('atlas-modal-vars');
    if (amVars) {
      const varsHtml = buildAtlasModalVarsHtml(zid);
      amVars.innerHTML = replaceUiEmojis(varsHtml);
      amVars.hidden = !varsHtml;
      amVars.scrollLeft = 0;
    }
    mb.dataset['zid'] = String(zid);
    mb.innerHTML = `<div class="atlas-stage-shell">${buildAtlasViewportHtml(zid)}</div>`;
    bindGymOverlayInteractions(modal);
    const entrance = grottoId === undefined || grottoId === null ? null : grottoMapTarget(grottoId);
    const pin = entrance?.zid === Number(zid) ? mb.querySelectorAll<HTMLElement>('.ap-grotto')[entrance.ordinal] : null;
    if (pin) {
      pin.classList.add('grotto-target');
      pin.setAttribute('aria-label', `${pin.getAttribute('aria-label')} #${grottoId}`);
      if (amSub) {
        amSub.textContent = `${pin.getAttribute('aria-label')} · ${pin.textContent}`;
      }
    }
    presentAtlas(modal, mb, box, pin);
    const liveSnap = getLiveLocationSnapshot();
    const livePrimary = pickPrimaryAtlasMapKey(liveSnap.zoneId, liveSnap.pos, getMapBoundsSync(), MAPS_META);
    if (livePrimary && livePrimary === String(zid)) {
      _lastFollowedAtlasKey = livePrimary;
    }
    _syncLivePlayerPins(liveSnap);
  }

  // Interactive drag-to-pan, wheel zoom & keyboard shortcuts inside full-screen map viewer
  (function initAtlasPanZoom() {
    const mb = document.querySelector<HTMLElement>('#atlas-modal-body');
    const modal = document.querySelector<HTMLElement>('#atlas-modal');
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
    const onDragMove = (e: MouseEvent) => {
      if (!dragging) {
        return;
      }
      mb.scrollLeft = sl - (e.clientX - sx);
      mb.scrollTop = st - (e.clientY - sy);
    };
    const endDrag = () => {
      if (!dragging) {
        return;
      }
      dragging = false;
      mb.classList.remove('dragging');
      window.removeEventListener('mousemove', onDragMove);
      window.removeEventListener('mouseup', endDrag);
      window.removeEventListener('blur', endDrag);
    };
    mb.addEventListener('mousedown', (e) => {
      if (e.button !== 0 || (isElement(e.target) && e.target.closest('.atlas-pin, button'))) {
        return;
      }
      dragging = true;
      sx = e.clientX;
      sy = e.clientY;
      sl = mb.scrollLeft;
      st = mb.scrollTop;
      mb.classList.add('dragging');
      window.addEventListener('mousemove', onDragMove);
      window.addEventListener('mouseup', endDrag);
      window.addEventListener('blur', endDrag);
    });
    mb.addEventListener('dblclick', (e) => {
      if (isElement(e.target) && e.target.closest('.atlas-pin, button')) {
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
      if (!isModalOpen(modal) || !isNode(e.target) || !modal.contains(e.target) || e.ctrlKey || e.metaKey || e.altKey) {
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

  function closeAtlasZoom(opts: { animate?: boolean } = {}): void {
    const modal = document.querySelector<HTMLElement>('#atlas-modal');
    const atlasWasOpen = Boolean(modal?.classList?.contains('is-open') || (isHtmlDialogElement(modal) && modal.open));
    const finishClose = () => {
      clearScene();
      // Hide CSS shell before leaving the top layer  -  Esc can clear [open]/::backdrop
      // while .is-open alone keeps the modal painted.
      if (modal) {
        modal.classList.remove('is-open');
      }
      dismissAtlas?.();
      dismissAtlas = undefined;
      const amVars = document.querySelector<HTMLElement>('#atlas-modal-vars');
      if (amVars) {
        amVars.innerHTML = '';
        amVars.hidden = true;
        amVars.scrollLeft = 0;
      }
      const mb = document.querySelector<HTMLElement>('#atlas-modal-body');
      if (mb) {
        mb.scrollTop = 0;
        mb.scrollLeft = 0;
        mb.innerHTML = '';
      }
      _setAtlasInteriorMode(false);
      hideAtlasTip();
      if (atlasTip && atlasTip.parentNode !== document.body) {
        document.body.append(atlasTip);
      }
    };
    if (modal) {
      dismissDialog(modal, finishClose, !atlasWasOpen || opts.animate === false);
    }
  }

  // Building interiors and inline gym layouts share pins, floors and legends.
  const _AK_COLORS: Record<string, [string, string]> = {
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

  function _akRowHtml(
    p: GuideMapPin,
    idx: number,
    kind: string,
    sub: string,
    onclickJs: string,
    gymZone?: number | string,
  ): string {
    const colors = _AK_COLORS[kind] || _AK_COLORS['warp'] || ['#065f46', '#ecfdf5'];
    const [bg, fg] = colors;
    const lbl = stripAtlasArrows(cleanPin(p.l || ''));
    const rawCode = (p.c || '').trim();
    const codeInner = ATLAS_CODE_ARROW_RE.test(rawCode)
      ? '<span class="icon-[lucide--arrow-right] size-3 shrink-0" aria-hidden="true"></span>'
      : esc(rawCode);
    const code = rawCode ? `<span class="ak-code" style="background:${bg};color:${fg}">${codeInner}</span>` : '';
    const itNm = p.it || '';
    const ik = itNm ? normalizeKey(itNm) : '';
    const ic =
      ik && ITEM_ICONS && ITEM_ICONS[ik]
        ? `<img class="ak-ic" src="${ITEM_ICONS[ik]}" width="24" height="24" decoding="async" alt="">`
        : '';
    const oc = onclickJs || (ik ? `openItemModal('${esc(ik)}')` : '');
    if (p.k === 'static' && oc) {
      return `<button type="button" class="ak-row ak-jump w-full bg-transparent text-left" aria-haspopup="dialog" onclick="${oc}">${code}<b>${esc(lbl)}</b></button>`;
    }
    const cls = oc ? 'ak-row ak-jump' : 'ak-row';
    const titleInner = ic ? `<span class="v2-ir-head">${ic}<b>${esc(lbl)}</b></span>` : `<b>${esc(lbl)}</b>`;
    const title = oc ? `<span class="ak-link">${titleInner}</span>` : titleInner;
    const cleanSub = stripAtlasArrows(cleanPin(sub))
      .replace(/^\s*Jump to\s+/i, '')
      .trim();
    const subNorm = cleanSub.replaceAll('\u00a0', ' ').replaceAll(/\s+/g, ' ').toLowerCase();
    const lblNorm = lbl.replaceAll('\u00a0', ' ').replaceAll(/\s+/g, ' ').toLowerCase();
    const subEl = cleanSub && subNorm !== lblNorm ? `<span class="ak-sub">${esc(cleanSub)}</span>` : '';
    const hover = gymZone ? `hiZonePin(${gymZone},${idx}` : `hiModalPin(${idx}`;
    return (
      `<div class="${cls}" onmouseenter="${hover},true)" onmouseleave="${hover},false)"${oc ? ` onclick="${oc}"` : ''}>` +
      `${code}<div class="v2-ir-name">${title}${subEl}</div></div>`
    );
  }

  function buildInteriorKeyHtml(zid: number | string): string {
    const m = MAPS_META[String(zid)] as GuideMapMeta | undefined;
    if (!m) {
      return '';
    }
    const pins = m.p || [];
    const groups: Array<[string, string, (pin: GuideMapPin) => boolean]> = [
      [
        'trainer',
        '<span class="icon-[lucide--swords] size-3 shrink-0 text-muted-foreground" aria-hidden="true"></span> Trainers',
        (p) => p.k === 'trainer',
      ],
      [
        'item',
        '<span class="icon-[lucide--package] size-3 shrink-0 text-muted-foreground" aria-hidden="true"></span> Item Pickups &amp; NPC Gifts',
        (p) => p.k === 'item',
      ],
      [
        'hidden',
        '<span class="icon-[lucide--sparkles] size-3 shrink-0 text-muted-foreground" aria-hidden="true"></span> Hidden Items · Dowsing Machine',
        (p) => p.k === 'hidden',
      ],
      [
        'later',
        '<span class="icon-[lucide--waves] size-3 shrink-0 text-muted-foreground" aria-hidden="true"></span> Return Later · Requires HM',
        (p) => p.k === 'later',
      ],
      [
        'postgame',
        '<span class="icon-[lucide--lock] size-3 shrink-0 text-muted-foreground" aria-hidden="true"></span> Return Later · Postgame / Story Unlock',
        (p) => p.k === 'postgame',
      ],
      [
        'grotto',
        '<span class="icon-[lucide--trees] size-3 shrink-0 text-muted-foreground" aria-hidden="true"></span> Hidden Grottos',
        (p) => p.k === 'grotto',
      ],
      [
        'special',
        '<span class="icon-[lucide--star] size-3 shrink-0 text-muted-foreground" aria-hidden="true"></span> Static, Gift &amp; Trade Pokémon',
        (p) => p.k === 'static' || p.k === 'gift' || p.k === 'trade',
      ],
      [
        'event',
        '<span class="icon-[lucide--zap] size-3 shrink-0 text-muted-foreground" aria-hidden="true"></span> Story Events &amp; NPCs',
        (p) => p.k === 'event',
      ],
      [
        'interior',
        '<span class="icon-[lucide--layers] size-3 shrink-0 text-muted-foreground" aria-hidden="true"></span> Stairs, Floors &amp; Rooms',
        (p) => p.k === 'interior',
      ],
      [
        'warp',
        '<span class="icon-[lucide--arrow-right-left] size-3 shrink-0 text-muted-foreground" aria-hidden="true"></span> Exits',
        (p) => p.k === 'warp',
      ],
    ];
    const secs: string[] = [];
    for (const [kind, title, test] of groups) {
      const rows: string[] = [];
      pins.forEach((p, idx) => {
        if (!test(p)) {
          return;
        }
        let sub = p.s || '';
        let oc = '';
        if (kind === 'trainer') {
          sub = `${p.f || 'SINGLE'} · ${p.t || ''}`;
        } else if (kind === 'interior' && p.iz) {
          sub = p.s || 'Open interior map';
        } else if (kind === 'warp') {
          const warpTarget = p.th || (p.tz ? `zone-${p.tz}` : '');
          if (p.iz) {
            sub = 'Open gate map';
          } else if (warpTarget && warpTarget !== `zone-${m.pz}`) {
            sub = p.s || (p.tl ? `Continue to ${p.tl}` : 'Jump to map');
          } else {
            sub = p.s || 'Return to overworld map';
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
          oc = `jumpToAtlasPin(${zid},${idx},event)`;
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

  // Old Nimbasa already has a generated walkthrough spread.
  function navigateToGymLayout(zid: number | string, map: MapMeta): boolean {
    const numZid = Number(zid);
    if (!map.ba && numZid !== OLD_NIMBASA_GYM) {
      return false;
    }
    if (isModalOpen(document.querySelector('#guide-modal'))) {
      ctx.modalShell.closeGuideModal({ animate: false });
    }
    const anchorZid = GYM_ANCHOR_ZONE[numZid] ?? numZid;
    scrollToMapTarget(`zone-${anchorZid}`);
    return true;
  }

  function insertGymLayouts(fragment: GuideDomRoot): void {
    for (const slot of fragment.querySelectorAll<HTMLElement>('[data-gym-layout]')) {
      const slotZid = Number(slot.dataset['gymLayout']);
      const renderZid = GYM_PRIMARY_ZONE[slotZid] ?? slotZid;
      const map = MAPS_META[String(renderZid)];
      if (!map?.ba) {
        continue;
      }
      const floors = _interiorNavHtml(renderZid, true);
      const portrait = map.w < map.h * 1.15;
      const layout = portrait ? 'rs-body-port' : 'rs-body-land';
      const width = Math.min(map.w, (720 * map.w) / map.h);
      const legendHtml = buildGymLegendHtml(renderZid);
      const body =
        renderZid === 29
          ? casteliaGymRoute()
          : `<div class="rs-body ${layout}" style="--port-w:${width}px">
               <div class="atlas-stage-col">${buildAtlasViewportHtml(renderZid, true)}${legendHtml}</div>
               <div class="atlas-key">${buildInteriorKeyHtml(renderZid)}</div>
             </div>`;
      replaceElementWithHtml(
        slot,
        replaceUiEmojis(
          `<article class="route-spread mb-3.5" id="zone-${slotZid}" data-zid="${renderZid}">
             <div class="rs-main-sec">
               <div class="rs-hdr"><h4 class="rs-title">${esc(map.t)}</h4>
                 <a class="bt-orig-link ak-link" href="#${map.ba}"><span>Gym Leader</span><span class="icon-[lucide--chevron-right] size-3 shrink-0" aria-hidden="true"></span></a>
               </div>
               ${floors ? `<div class="atlas-var-bar">${floors}</div>` : ''}
               ${body}
             </div>
           </article>`,
        ),
      );
    }
  }

  function openInteriorMap(zid: number | string): void {
    if (!coreReady) {
      ensureCoreLoaded()
        .then(() => {
          openInteriorMap(zid);
        })
        .catch(() => {});
      return;
    }
    const m = MAPS_META[String(zid)];
    if (!m) {
      return;
    }
    if (navigateToGymLayout(zid, m)) {
      return;
    }
    const modal = document.getElementById('atlas-modal');
    const mb = document.getElementById('atlas-modal-body');
    if (!modal || !mb) {
      return;
    }
    hideAtlasTip();
    clearScene();
    _setAtlasInteriorMode(true);
    const amTtl = document.getElementById('atlas-modal-ttl');
    if (amTtl) {
      amTtl.textContent = m.t || 'Interior';
    }
    const amSub = document.getElementById('atlas-modal-sub');
    if (amSub) {
      const poi = _interiorPoiSummary(m.p || []);
      amSub.textContent = [m.pt, poi].filter(Boolean).join(' · ');
    }
    const amVars = document.getElementById('atlas-modal-vars');
    if (amVars) {
      const nh = _interiorNavHtml(zid);
      amVars.innerHTML = replaceUiEmojis(nh || '');
      amVars.hidden = !nh;
    }
    const amFoot = document.getElementById('atlas-modal-foot');
    if (amFoot) {
      amFoot.innerHTML = _interiorFooterHtml(zid, m);
    }
    const key = document.getElementById('atlas-modal-key');
    if (key) {
      const gymLeg = buildGymLegendHtml(zid);
      key.innerHTML = replaceUiEmojis(`${gymLeg}${buildInteriorKeyHtml(zid)}`);
      upgradeMapActions(key);
      key.scrollTop = 0;
    }
    mb.dataset['zid'] = String(zid);
    mb.dataset['interior'] = '1';
    mb.innerHTML = `<div class="atlas-stage-shell">${buildAtlasViewportHtml(zid)}</div>`;
    bindGymOverlayInteractions(modal);
    presentAtlas(modal, mb);
    const liveSnap = getLiveLocationSnapshot();
    const livePrimary = pickPrimaryAtlasMapKey(liveSnap.zoneId, liveSnap.pos, getMapBoundsSync(), MAPS_META);
    if (livePrimary && livePrimary === String(zid)) {
      _lastFollowedAtlasKey = livePrimary;
    }
    _syncLivePlayerPins(liveSnap);
  }

  function exitInteriorMap(zid: number | string): void {
    const m = MAPS_META[String(zid)];
    closeAtlasZoom({ animate: false });
    if (m?.pz) {
      scrollToMapTarget(`zone-${m.pz}`);
    }
  }

  function _flashJumpTarget(el: Element | null | undefined): void {
    if (!el) {
      return;
    }
    ctx.scroll.scrollToAnchor(el, { behavior: scrollBehavior(), centerIfSmall: true, flashClass: 'tr-jump-hi' });
  }

  function scrollToMapTrainer(zid: number | string, tid: number | string): void {
    const modal = document.querySelector('#atlas-modal');
    const interior = document.getElementById('atlas-modal-body')?.dataset['interior'] === '1';
    const hasTeam = tid && battleTrainer(String(tid));
    if (isModalOpen(modal) && !(interior && hasTeam)) {
      closeAtlasZoom({ animate: false });
    }
    hideAtlasTip();
    if (hasTeam) {
      ctx.modalCatalog.openTrainerModal(String(tid));
      return;
    }
    const el =
      ctx.scroll.ensureTargetHydrated(`tr-z${zid}-${tid}`) || document.querySelector(`.rt-card[data-tid="${tid}"]`);
    if (el) {
      _flashJumpTarget(el);
    }
  }

  function scrollToMapBattleEvent(zid: number | string, pinIdx: number): void {
    const modal = document.querySelector('#atlas-modal');
    if (isModalOpen(modal)) {
      closeAtlasZoom({ animate: false });
    }
    hideAtlasTip();
    const m = MAPS_META[String(zid)];
    const p = m?.p?.[pinIdx];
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
    let target: Element | null | undefined = null;
    if (tokens.length > 0) {
      target =
        cands.find((c) => tokens.every((tk) => (c.textContent || '').toLowerCase().includes(tk))) ||
        cands.find((c) => tokens.some((tk) => (c.textContent || '').toLowerCase().includes(tk)));
    }
    if (!target && zoneEl) {
      target = zoneEl.querySelector('.mb-card, .rs-tr-wrap, .sd-card');
    }
    if (target) {
      _flashJumpTarget(target);
    }
  }

  function scrollToMapTarget(targetId: string, pageId?: string): void {
    const modal = document.querySelector('#atlas-modal');
    if (isModalOpen(modal)) {
      closeAtlasZoom({ animate: false });
    }
    hideAtlasTip();
    // Connection / warp jumps must leave the World Map  -  otherwise the guide
    // scrolls underneath an open dialog and the link looks dead.
    if (typeof ctx.win.closeWorldMapModal === 'function') {
      try {
        ctx.win.closeWorldMapModal();
      } catch {
        // World Map may already be closed.
      }
    }
    if (appState.edition === 'unwritten' && targetId.startsWith('zone-')) {
      const activePage = document.querySelector<HTMLElement>('#view-guide')?.dataset['milestone'];
      const remapped = resolveActThreeZoneAnchor(targetId, activePage);
      if (remapped) {
        targetId = remapped;
      } else {
        const vol2Ch = getIdMapSync()?.[targetId];
        const zid = targetId.slice('zone-'.length);
        if ((vol2Ch === 'ch-11' || vol2Ch === 'ch-12') && MAPS_META[zid]) {
          openInteriorMap(Number(zid));
          return;
        }
      }
    }
    const isBlock =
      targetId.startsWith('zone-') ||
      targetId.startsWith('v3-a3-') ||
      targetId.startsWith('v3-kanto-') ||
      targetId.startsWith('v3-sinnoh-') ||
      targetId.startsWith('ch-') ||
      targetId.startsWith('app-') ||
      targetId.startsWith('boss-') ||
      targetId.startsWith('enc-card-') ||
      targetId.startsWith('gift-') ||
      targetId === 'join-avenue';
    ctx.scroll.scrollToAnchor(targetId, {
      behavior: scrollBehavior(),
      centerIfSmall: !isBlock,
      flashClass: 'warp-jump-hi',
      updateHash: true,
      ...(pageId ? { page: pageId } : null),
    });
  }

  function scrollToMapZone(tzid: number | string): void {
    scrollToMapTarget(`zone-${tzid}`);
  }

  // 4-Season Tabs on Encounter Cards (hydrates inactive season <template> on demand!)

  function boot(): void {
    for (const vp of document.querySelectorAll('[data-atlas-layout]')) {
      atlasObserver.observe(vp);
    }
    document.addEventListener('focusin', (event) => {
      const pin = event.target;
      if (!isHtmlElement(pin) || !pin.matches('.atlas-pin:focus-visible')) {
        return;
      }
      const rect = pin.getBoundingClientRect();
      const zid = pin.closest<HTMLElement>('[data-zid]')?.dataset['zid'];
      const pi = pin.dataset['pi'];
      let tipHtml = pinTooltipHtml(atlasPinRecords.get(pin));
      if (!tipHtml && zid && pi !== undefined && MAPS_META[zid]) {
        const pins = getActiveMapPins(zid);
        const p = pins?.[Number(pi)];
        if (p) {
          const gateZid = pin.dataset['gateZid'];
          tipHtml = gateZid ? routeGateTooltipHtml(Number(zid), Number(gateZid)) : pinTooltipHtml(p, Number(zid));
        }
      }
      if (!tipHtml) {
        const full = pin.getAttribute('aria-label');
        if (!full || (pin.matches('.ap-warp') && full === pin.textContent)) {
          return;
        }
        tipHtml = esc(full);
      }
      showAtlasTip({ currentTarget: pin, clientX: rect.left, clientY: rect.bottom }, tipHtml);
    });
    document.addEventListener('focusout', (event) => {
      if (event.target === _atlasTipOwner && isElement(event.target) && event.target.matches('.atlas-pin')) {
        hideAtlasTip();
      }
    });

    window.addEventListener(
      'resize',
      () => {
        _atlasResizing = true;
        if (_atlasResizeEndTimer) {
          clearTimeout(_atlasResizeEndTimer);
        }
        _atlasResizeEndTimer = window.setTimeout(() => {
          _atlasResizeEndTimer = 0;
          _atlasResizing = false;
          if (dirtyAtlasViewports.size > 0) {
            _scheduleAtlasFlush();
          }
        }, 120);
      },
      { passive: true },
    );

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

    ['atlas-modal', 'guide-modal'].forEach((id) => {
      const dlg = document.getElementById(id);
      if (!dlg) {
        return;
      }
      let lastTouchX = 0;
      let lastTouchY = 0;
      dlg.addEventListener(
        'touchstart',
        (e) => {
          const firstTouch = e.touches?.[0];
          if (!isModalOpen(dlg) || e.touches?.length !== 1 || !firstTouch) {
            return;
          }
          lastTouchX = firstTouch.clientX;
          lastTouchY = firstTouch.clientY;
        },
        { passive: true },
      );
      const guardBgScroll = (e: WheelEvent | TouchEvent) => {
        if (!isModalOpen(dlg)) {
          return;
        }
        const isTouch = e.type === 'touchmove';
        let delta: { dx: number; dy: number } | null = null;
        if (isTouch && 'touches' in e) {
          const t = e.touches[0];
          if (e.touches.length !== 1 || !t) {
            return;
          }
          delta = { dx: t.clientX - lastTouchX, dy: t.clientY - lastTouchY };
          lastTouchX = t.clientX;
          lastTouchY = t.clientY;
        }
        if (!canModalScrollInDirection(isElement(e.target) ? e.target : null, dlg, delta) && e.cancelable) {
          e.preventDefault();
        }
      };
      dlg.addEventListener('wheel', guardBgScroll, { passive: false });
      dlg.addEventListener('touchmove', guardBgScroll, { passive: false });
    });
    const disposeLivePins = () => {
      if (_liveUnsub) {
        _liveUnsub();
        _liveUnsub = null;
      }
      if (_peersUnsub) {
        _peersUnsub();
        _peersUnsub = null;
      }
      if (_liveRafId && typeof cancelAnimationFrame === 'function') {
        cancelAnimationFrame(_liveRafId);
        _liveRafId = 0;
      }
      for (const anim of _sessionAnims.values()) {
        anim.active = false;
      }
    };
    const wAny = window as Window & { __bb2DisposeLiveAtlasPins?: () => void };
    wAny.__bb2DisposeLiveAtlasPins?.();
    wAny.__bb2DisposeLiveAtlasPins = disposeLivePins;
    const hot = (import.meta as ImportMeta & { hot?: { dispose?: (cb: () => void) => void } }).hot;
    hot?.dispose?.(disposeLivePins);

    _liveUnsub = liveLocation.subscribe((loc) => {
      _syncLivePlayerPins(loc, getLivePeersSnapshot());
    });
    _peersUnsub = livePeers.subscribe((peers) => {
      _syncLivePlayerPins(getLiveLocationSnapshot(), peers);
    });
    guideWindow().centerAtlasOnLivePlayer = () => {
      const loc = getLiveLocationSnapshot();
      const mb = document.querySelector<HTMLElement>('#atlas-modal-body');
      const primaryKey = pickPrimaryAtlasMapKey(loc.zoneId, loc.pos, getMapBoundsSync(), MAPS_META);
      if (!primaryKey) {
        guideWindow().openWorldMapModal?.();
        return;
      }
      if (mb?.dataset['zid'] === primaryKey) {
        _lastFollowedAtlasKey = primaryKey;
        _syncLivePlayerPins(loc);
        _centerModalOnPlayerPin();
        return;
      }
      _lastFollowedAtlasKey = primaryKey;
      const meta = MAPS_META[primaryKey];
      if (meta?.int) {
        openInteriorMap(Number(primaryKey));
      } else if (meta) {
        openAtlasZoomByZid(Number(primaryKey), '');
      }
      requestAnimationFrame(_centerModalOnPlayerPin);
    };
  }

  return {
    showAtlasTip,
    moveAtlasTip,
    hideAtlasTip,
    getActiveMapPins,
    jumpToRouteGate,
    jumpToAtlasPin,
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
    openAtlasScene,
    closeAtlasZoom,
    openInteriorMap,
    exitInteriorMap,
    hiModalPin,
    scrollToMapTrainer,
    scrollToMapBattleEvent,
    scrollToMapTarget,
    scrollToMapZone,
    upgradeRouteGates: _upgradeRouteGates,
    upgradeEditorialSpreads: _upgradeEditorialSpreads,
    upgradeAtlasChrome: _upgradeAtlasChrome,
    flushPendingBossScouting: _flushPendingBossScouting,
    insertGymLayouts,
    observeViewport(vp: Element) {
      atlasObserver.observe(vp);
    },
    unobserveViewport: releaseViewport,
    deleteDirtyViewport(vp: HTMLElement) {
      dirtyAtlasViewports.delete(vp);
    },
    boot,
  };
}
