export const FORBIDDEN_TRACKER_KEYS: ReadonlySet<string> = new Set(['__proto__', 'constructor', 'prototype']);

export type TrackerCategoryKey = 'mp' | 'ki' | 'tm' | 'gr' | 'gift' | 'trade' | 'leg' | 'boss' | 'obj' | 'tr';

export interface TrackerTotals {
  mp: number;
  ki: number;
  tm: number;
  gr: number;
  gift: number;
  trade: number;
  leg: number;
  boss: number;
  obj: number;
  tr: number;
  dexSpecies: number;
  dexForms: number;
}

export interface TrackerStats {
  readonly done: Record<TrackerCategoryKey, number>;
  readonly caughtSpecies: number;
  readonly caughtForms: number;
  readonly guideDone: number;
  readonly guideTotal: number;
}

export interface TrackerGroupState {
  readonly checked: boolean;
  readonly indeterminate: boolean;
  readonly done: number;
  readonly total: number;
}

export interface ParsedTrackerImport {
  readonly items: Record<string, 1>;
  readonly giftChoices: Record<string, string>;
  readonly starter: string | null;
}

export function isSafeTrackerKey(key: string): boolean {
  return key.length > 0 && !FORBIDDEN_TRACKER_KEYS.has(key);
}

type JsonPrimitive = string | number | boolean | null;
type JsonValue = JsonPrimitive | ReadonlyArray<JsonValue> | { readonly [key: string]: JsonValue };
type JsonObject = { readonly [key: string]: JsonValue };

function isPlainRecord(value: JsonValue | undefined): value is JsonObject {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export function parseTrackerImportJson(
  rawJson: string,
  formatErrorMsg = 'Invalid tracker JSON format.',
): ParsedTrackerImport {
  const parsed: JsonValue = JSON.parse(rawJson);
  if (!isPlainRecord(parsed)) {
    throw new Error(formatErrorMsg);
  }
  const rawItems = 'items' in parsed && isPlainRecord(parsed['items']) ? parsed['items'] : parsed;
  const items: Record<string, 1> = {};
  for (const [key, val] of Object.entries(rawItems)) {
    if (
      val &&
      isSafeTrackerKey(key) &&
      key !== 'v' &&
      key !== 'savedAt' &&
      key !== 'giftChoices' &&
      key !== 'starter'
    ) {
      items[key] = 1;
    }
  }
  const giftChoices: Record<string, string> = {};
  const rawGifts = parsed['giftChoices'];
  if (isPlainRecord(rawGifts)) {
    for (const [key, val] of Object.entries(rawGifts)) {
      if (isSafeTrackerKey(key) && typeof val === 'string') {
        giftChoices[key] = val;
      }
    }
  }
  const starter = typeof parsed['starter'] === 'string' ? parsed['starter'] : null;
  return { items, giftChoices, starter };
}

export function computeTrackerStats(
  trk: Readonly<Record<string, 1 | number | boolean | undefined>>,
  totals: Readonly<TrackerTotals>,
  trackedSpecies: ReadonlyMap<number, number>,
): TrackerStats {
  const done: Record<TrackerCategoryKey, number> = {
    mp: 0,
    ki: 0,
    tm: 0,
    gr: 0,
    gift: 0,
    trade: 0,
    leg: 0,
    boss: 0,
    obj: 0,
    tr: 0,
  };
  const caughtSp = new Set<number>();
  let caughtForms = 0;

  for (const key of Object.keys(trk)) {
    if (!trk[key]) {
      continue;
    }
    const colon = key.indexOf(':');
    const pref = colon >= 0 ? key.slice(0, colon) : key;
    if (pref === 'mon') {
      const pidx = Number(key.slice(4));
      const sp = trackedSpecies.get(pidx);
      if (sp !== undefined) {
        caughtForms += 1;
        caughtSp.add(sp);
      }
    } else if (pref in done) {
      // Guarded by `pref in done`, which only holds TrackerCategoryKey own keys.
      done[pref as TrackerCategoryKey] += 1;
    }
  }

  const guideTotal =
    totals.mp +
    totals.ki +
    totals.tm +
    totals.gr +
    totals.gift +
    totals.trade +
    totals.leg +
    totals.boss +
    totals.obj +
    (totals.tr || 0) +
    totals.dexSpecies;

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

  return {
    done,
    caughtSpecies: caughtSp.size,
    caughtForms,
    guideDone,
    guideTotal,
  };
}

export function computeGroupState(
  members: ReadonlyArray<string>,
  trk: Readonly<Record<string, 1 | number | boolean | undefined>>,
): TrackerGroupState {
  const total = members.length;
  if (total === 0) {
    return { checked: false, indeterminate: false, done: 0, total: 0 };
  }
  let done = 0;
  for (const mk of members) {
    if (trk[mk]) {
      done += 1;
    }
  }
  return {
    checked: done === total,
    indeterminate: done > 0 && done < total,
    done,
    total,
  };
}

const justCheckedTimers = new WeakMap<HTMLElement, ReturnType<typeof setTimeout>>();

export function pulseJustChecked(el: HTMLElement | null | undefined, ms = 360): void {
  if (!el) {
    return;
  }
  const prev = justCheckedTimers.get(el);
  if (prev !== undefined) {
    clearTimeout(prev);
  }
  el.classList.remove('is-just-checked');
  void el.offsetWidth;
  el.classList.add('is-just-checked');
  const timer = setTimeout(() => {
    el.classList.remove('is-just-checked');
    justCheckedTimers.delete(el);
  }, ms);
  justCheckedTimers.set(el, timer);
}
