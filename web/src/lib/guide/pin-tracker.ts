import { trkKeyForTid } from '../assets';
import type { GuideMapPin } from './engine-context';

export interface PinTrackerBinding {
  readonly key: string;
  readonly group?: ReadonlyArray<string>;
}

const EVENT_ANCHOR_BINDINGS: Readonly<Record<string, PinTrackerBinding>> = {
  'sd-hugh-pwt': { key: 'boss:hugh-3' },
  'join-avenue-hub': { key: 'ev:490:E1' },
  'sd-tr-342': { key: 'sd:342', group: ['tr:342', 'tr:356'] },
  'sd-tr-687': { key: 'sd:687', group: ['tr:687', 'tr:688', 'tr:689'] },
  'mb-tr-821': { key: 'mb:821', group: ['tr:821', 'tr:820', 'tr:817'] },
};

const EV_ANCHOR_RE = /^ev-(\d+)-(e\d+)$/i;
const BATTLE_ANCHOR_RE = /^(?:sd|mb)-tr-(\d+)$/i;

/** Resolve the tracker key (and optional multi-trainer group) for a story-event anchor id. */
export function resolveEventAnchorTracker(anchor: string | null | undefined): PinTrackerBinding | null {
  const clean = (anchor || '').replace(/^#/, '').trim();
  if (!clean) {
    return null;
  }
  const explicit = EVENT_ANCHOR_BINDINGS[clean];
  if (explicit) {
    return explicit;
  }
  const evMatch = EV_ANCHOR_RE.exec(clean);
  if (evMatch?.[1] && evMatch[2]) {
    return { key: `ev:${evMatch[1]}:${evMatch[2].toUpperCase()}` };
  }
  const battleMatch = BATTLE_ANCHOR_RE.exec(clean);
  if (battleMatch?.[1]) {
    return { key: trkKeyForTid(battleMatch[1]) };
  }
  return null;
}

/** Resolve the tracker binding for any map pin in MAPS_META. */
export function resolveMapPinTracker(
  zid: number | string,
  idx: number,
  pin: Pick<GuideMapPin, 'k' | 'id' | 'ea' | 'c'> | null | undefined,
): PinTrackerBinding | null {
  if (!pin || pin.k === 'warp' || pin.k === 'interior') {
    return null;
  }
  if (pin.k === 'trainer' && pin.id && pin.id > 0) {
    return { key: trkKeyForTid(pin.id) };
  }
  if (pin.k === 'event') {
    return resolveEventAnchorTracker(pin.ea) ?? { key: `mp:${zid}:${idx}` };
  }
  return { key: `mp:${zid}:${idx}` };
}

/** Return whether a pin's tracker binding is currently completed in TRK. */
export function isPinTrackerDone(
  binding: PinTrackerBinding | null | undefined,
  trk: Readonly<Record<string, 1 | number | boolean | undefined>> | null | undefined,
): boolean {
  if (!binding || !trk) {
    return false;
  }
  if (binding.group && binding.group.length > 0) {
    return Boolean(trk[binding.key]) || binding.group.every((mk) => Boolean(trk[mk]));
  }
  return Boolean(trk[binding.key]);
}
