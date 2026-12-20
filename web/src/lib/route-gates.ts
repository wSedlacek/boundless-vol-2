import { warpLabel } from './warp-label';

export interface RouteGatePin {
  k?: string;
  iz?: number;
  tz?: number;
  th?: string;
  tl?: string;
  l?: string;
}

export interface RouteGateMapEntry {
  t?: string;
  int?: number;
  p?: readonly RouteGatePin[];
}

export interface RouteGateTarget {
  gateZid: number;
  gateTitle: string;
  nextAnchor: string;
  nextZid: number | null;
  nextTitle: string;
  contentsCount: number;
  contentsSummary: string;
}

export interface GateModifierEvent {
  altKey?: boolean;
  shiftKey?: boolean;
}

const ROUTE_GATE_TITLE_RE = /\bgate\b/i;

function isSameOutdoorZone(
  currentZid: number,
  currentStr: string,
  targetZid: number | undefined,
  anchor: string,
): boolean {
  if (anchor === `zone-${currentStr}`) {
    return true;
  }
  if (targetZid === undefined) {
    return false;
  }
  if (String(targetZid) === currentStr) {
    return true;
  }
  // Split routes encode segments as `<baseZid>01` / `<baseZid>02` (e.g. 26302 -> 263).
  if (Number.isFinite(currentZid) && currentZid >= 10_000 && Math.floor(currentZid / 100) === targetZid) {
    return true;
  }
  if (Number.isFinite(currentZid) && targetZid >= 10_000 && Math.floor(targetZid / 100) === currentZid) {
    return true;
  }
  return false;
}

function summarizeGateContents(pins: readonly RouteGatePin[]): { count: number; summary: string } {
  let trainers = 0;
  let items = 0;
  let specials = 0;
  let events = 0;

  for (const pin of pins) {
    if (pin.k === 'trainer') {
      trainers++;
    } else if (pin.k === 'item' || pin.k === 'hidden' || pin.k === 'later' || pin.k === 'postgame') {
      items++;
    } else if (pin.k === 'static' || pin.k === 'gift' || pin.k === 'trade') {
      specials++;
    } else if (pin.k === 'event') {
      events++;
    }
  }

  const parts: Array<string> = [];
  if (trainers > 0) {
    parts.push(`${trainers} Trainer${trainers === 1 ? '' : 's'}`);
  }
  if (items > 0) {
    parts.push(`${items} Item${items === 1 ? '' : 's'}`);
  }
  if (specials > 0) {
    parts.push(`${specials} Special`);
  }
  if (events > 0) {
    parts.push(`${events} Event${events === 1 ? '' : 's'}`);
  }

  return {
    count: trainers + items + specials + events,
    summary: parts.join(' · '),
  };
}

const UNICODE_ARROW_RE = /[\u2190-\u2199\u21c4\u21d0-\u21d4\u2794\u279c-\u27a4]/gu;

function cleanExitTitle(raw: string): string {
  const stripped = raw
    .replaceAll(UNICODE_ARROW_RE, '')
    .replace(/^->\s*/, '')
    .replace(/^Exit\s*\((.+)\)$/i, '$1')
    .replaceAll(/\s{2,}/g, ' ')
    .trim();
  return warpLabel(stripped) || stripped;
}

/**
 * Resolve an outdoor -> route-gate interior link to the single destination map on
 * the far side of the gate. Returns `null` for non-gates (including "Plasma Frigate"),
 * interior-to-interior links, 0-exit stubs, and multi-exit ambiguous gates.
 */
export function resolveRouteGate(
  currentZid: number | string | null | undefined,
  gateZid: number | string | null | undefined,
  maps: Readonly<Record<string, RouteGateMapEntry | undefined>> | null | undefined,
): RouteGateTarget | null {
  if (currentZid === null || currentZid === undefined || gateZid === null || gateZid === undefined || !maps) {
    return null;
  }

  const currentStr = String(currentZid);
  const currentNum = Number(currentZid);
  const gateNum = Number(gateZid);
  if (!Number.isFinite(gateNum) || gateNum <= 0) {
    return null;
  }

  if (maps[currentStr]?.int === 1) {
    return null;
  }

  const gate = maps[String(gateNum)];
  if (gate?.int !== 1 || !ROUTE_GATE_TITLE_RE.test(gate.t || '')) {
    return null;
  }

  const pins = gate.p || [];
  const otherExits = new Map<string, { nextZid: number | null; nextTitle: string }>();

  for (const pin of pins) {
    if (pin.k !== 'warp') {
      continue;
    }
    const anchor = pin.th ? String(pin.th) : pin.tz !== undefined ? `zone-${pin.tz}` : '';
    if (!anchor) {
      continue;
    }
    if (isSameOutdoorZone(currentNum, currentStr, pin.tz, anchor)) {
      continue;
    }
    if (!otherExits.has(anchor)) {
      const targetMap = pin.tz !== undefined ? maps[String(pin.tz)] : undefined;
      const rawTitle = pin.tl || targetMap?.t || pin.l || '';
      otherExits.set(anchor, {
        nextZid: pin.tz ?? null,
        nextTitle: cleanExitTitle(rawTitle) || 'next map',
      });
    }
  }

  if (otherExits.size !== 1) {
    return null;
  }

  const entry = otherExits.entries().next().value;
  if (!entry) {
    return null;
  }
  const [nextAnchor, dest] = entry;
  const { count, summary } = summarizeGateContents(pins);

  return {
    gateZid: gateNum,
    gateTitle: gate.t || 'Route Gate',
    nextAnchor,
    nextZid: dest.nextZid,
    nextTitle: dest.nextTitle,
    contentsCount: count,
    contentsSummary: summary,
  };
}

export function resolveRouteGatePin(
  currentZid: number | string | null | undefined,
  pin: RouteGatePin | null | undefined,
  maps: Readonly<Record<string, RouteGateMapEntry | undefined>> | null | undefined,
): RouteGateTarget | null {
  if (!pin?.iz || (pin.k !== 'interior' && pin.k !== 'warp')) {
    return null;
  }
  return resolveRouteGate(currentZid, pin.iz, maps);
}

/** True when the user held Alt (Option) or Shift to open the gate interior instead of jumping through. */
export function wantsGateInterior(event?: GateModifierEvent | null): boolean {
  return Boolean(event && (event.altKey || event.shiftKey));
}

/** Compact button label keeping gate rows readable while tooltips carry the full loot breakdown. */
export function formatGateInteriorButtonLabel(
  gate: Pick<RouteGateTarget, 'contentsCount' | 'contentsSummary'>,
): string {
  if (gate.contentsCount > 0) {
    return `Inside · ${gate.contentsCount}`;
  }
  return 'Inside Gate';
}
