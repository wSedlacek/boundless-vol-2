import { calcRawStat, getNatureMultipliers, normKey, TYPE_ID } from '../damage-calc';
import { normalizeMonGender } from './battle-wire';
import { planBreeding } from './day-care';
import { t } from '../i18n';
import type { DexEntry, EvoEdge, MoveRow, PfData } from '../types';
import type { ParsedMon, StoredBox } from './save-parser';

function expThreshold(level: number, group: number): number {
  const cube = level ** 3;
  switch (group) {
    case 1:
      if (level <= 50) {
        return Math.floor((cube * (100 - level)) / 50);
      }
      if (level <= 68) {
        return Math.floor((cube * (150 - level)) / 100);
      }
      if (level <= 98) {
        return Math.floor((cube * Math.floor((1911 - 10 * level) / 3)) / 500);
      }
      return Math.floor((cube * (160 - level)) / 100);
    case 2: {
      const factor =
        level <= 15 ? Math.floor((level + 1) / 3) + 24 : level <= 36 ? level + 14 : Math.floor(level / 2) + 32;
      return Math.floor((cube * factor) / 50);
    }
    case 3:
      return Math.floor((6 * cube) / 5) - 15 * level ** 2 + 100 * level - 140;
    case 4:
      return Math.floor((4 * cube) / 5);
    case 5:
      return Math.floor((5 * cube) / 4);
    default:
      return cube;
  }
}

export function boxedLevel(exp: number, group: number): number {
  let low = 1;
  let high = 100;
  while (low < high) {
    const mid = Math.ceil((low + high) / 2);
    if (expThreshold(mid, group) <= exp) {
      low = mid;
    } else {
      high = mid - 1;
    }
  }
  return low;
}

export interface DexPlanOptions {
  timeOfDay?: number | undefined;
  fieldWeather?: number | undefined;
  protectMarked?: boolean;
  protectEvent?: boolean;
  living: boolean;
  pcOnly: boolean;
  fiveLevels: boolean;
  itemsOnHand: boolean;
  noItems: boolean;
}

function projectedStat(mon: ParsedMon, base: DexEntry, level: number, index: 1 | 2) {
  const stat = base.st?.[index];
  const iv = mon.ivs?.[index];
  const ev = mon.evs?.[index];
  if (stat === undefined || iv === undefined || ev === undefined) {
    return undefined;
  }
  const nature = getNatureMultipliers(mon.nature);
  return calcRawStat(stat, level, iv, ev, false, nature.plus === index ? 1.1 : nature.minus === index ? 0.9 : 1);
}

function branchMatches(mon: ParsedMon, source: DexEntry, target: DexEntry) {
  if (source.d === 265 && mon.pid && /^[0-9a-f]{8}$/i.test(mon.pid)) {
    return target.d === (Number.parseInt(mon.pid.slice(0, 4), 16) % 10 < 5 ? 266 : 268);
  }
  // Form masks from bb2_toxtricity_nature_matches.
  if (source.d === 848 && target.d === 849 && mon.nature >= 0 && mon.nature < 25) {
    return Boolean((target.f === 1 ? 0x00_b7_94_a2 : 0x01_48_6b_5d) & (1 << mon.nature));
  }
  return true;
}

interface Step {
  target: DexEntry;
  condition: string;
  itemLocation: string;
}

interface Suggestion {
  steps: Array<Step>;
  copies: number;
  target: DexEntry;
  source: DexEntry;
  location: string;
  level: number;
  gap: number | undefined;
  egg: boolean;
  shiny: boolean;
  effort: number;
}

export function planOwnedEntries(
  party: ReadonlyArray<ParsedMon>,
  boxes: Record<number, StoredBox>,
  caught: ReadonlySet<number>,
  forms: ReadonlyMap<string, DexEntry>,
  byIndex: Record<number, DexEntry>,
  edges: Record<string, Array<EvoEdge>>,
  items: PfData['itemsById'],
  owned: ReadonlySet<number>,
  options: Partial<DexPlanOptions> = {},
  moves: Readonly<Record<number, MoveRow>> = {},
  ownedForms?: ReadonlySet<string>,
) {
  const locations = new Map<string, string>();
  for (const id of owned) {
    const key = items?.[id]?.[1];
    if (key) {
      locations.set(key, '🎒');
    }
  }
  const teammates = party.filter((m) => !m.egg);
  const roster = party.map((mon) => ({ mon, box: 0 }));
  for (const [index, box] of Object.entries(boxes)) {
    for (const mon of box.mons) {
      roster.push({ mon, box: Number(index) + 1 });
    }
  }
  // Party and box updates can arrive separately during a transfer.
  const seenPids = new Set<string>();
  const located = roster.flatMap(({ mon, box }) => {
    if (mon.pid && mon.pid !== '00000000') {
      const id = mon.species + ':' + mon.pid.toLowerCase();
      if (seenPids.has(id)) {
        return [];
      }
      seenPids.add(id);
    }
    const location = (box ? 'PC ' + box : t('nav.team')) + ' · #' + (mon.slot + 1);
    const key = items?.[mon.heldItem]?.[1];
    if (key && !mon.egg) {
      locations.set(key, location);
    }
    return [{ mon, box, location }];
  });
  function protectedCopy(mon: ParsedMon) {
    return (options.protectMarked && mon.markings !== 0) || (options.protectEvent && mon.fateful !== false);
  }
  const keep = new Map<number, ParsedMon>();
  const living = new Set<number>();
  for (const { mon, box } of located) {
    if (mon.egg) {
      continue;
    }
    living.add(mon.species);
    if (!mon.form && (!keep.has(mon.species) || mon.shiny || protectedCopy(mon) || (!box && options.pcOnly))) {
      keep.set(mon.species, mon);
    }
  }
  const registered = (id: number) => (options.living ? living.has(id) : caught.has(id));
  const suggestions: Array<Suggestion> = [];
  for (const { mon, box, location } of located) {
    const source = forms.get(`${mon.species}-${mon.form}`);
    if (!source || (!box && options.pcOnly)) {
      continue;
    }
    const base = { source, location, shiny: mon.shiny, egg: mon.egg };
    if (mon.egg) {
      if (!registered(source.d) && !options.fiveLevels) {
        suggestions.push({ ...base, target: source, steps: [], copies: 1, level: 0, gap: undefined, effort: -1 });
      }
      continue;
    }
    if (protectedCopy(mon)) {
      continue;
    }
    if (options.living && (mon.shiny || mon.form || keep.get(mon.species) === mon)) {
      continue;
    }
    const level = box && mon.exp && source.bi ? boxedLevel(mon.exp, source.bi[5]) : mon.level;
    const gender = normalizeMonGender(mon.gender);
    const paths: Array<Suggestion> = [];
    const known = mon.moves?.map((id) => moves[id]).filter((row) => row !== undefined) ?? [];
    function requirements(current: DexEntry, condition: string, atLevel: number, key: string) {
      const checks: string[] = [];
      let missing = false;
      const check = (met: boolean | undefined, detail = '') => {
        checks.push([met === undefined ? '?' : met ? '✓' : '⚠', detail].filter(Boolean).join(' '));
        if (met !== true) {
          missing = true;
        }
      };
      // The first eligible level-up branch wins, even if that target is already registered.
      if (current.d === 133 && condition.startsWith('Friendship (')) {
        if (known.some((move) => move[1] === TYPE_ID.Fairy)) {
          check(false);
        }
      }
      if (condition.includes('Friendship')) {
        check(
          mon.friendship === undefined ? undefined : mon.friendship >= 160,
          '♥ ' + (mon.friendship ?? '?') + '/160',
        );
      }
      if (condition.includes('Fairy Move')) {
        check(known.some((move) => move[1] === TYPE_ID.Fairy));
      }
      if (condition.includes('knowing ')) {
        const name = normKey(condition.split('knowing ')[1]);
        check(known.some((move) => normKey(move[0]) === name));
      }
      if (condition.includes('Companion')) {
        check(
          mon.companionSteps === undefined ? undefined : mon.companionSteps >= 1000,
          (mon.companionSteps ?? '?') + '/1000',
        );
      }
      if (condition.includes('Remoraid')) {
        check(teammates.some((m) => m.species === 223));
      }
      if (condition.includes('Dark in party')) {
        check(teammates.some((m) => m !== mon && forms.get(m.species + '-' + m.form)?.t.includes(TYPE_ID.Dark)));
      }
      if (condition.includes('Empty Slot')) {
        const partySize = party.length + (box ? 1 : 0);
        check(partySize < 6, partySize + '/6');
      }
      if (condition.includes('Atk ')) {
        const atk = projectedStat(mon, current, atLevel, 1);
        const def = projectedStat(mon, current, atLevel, 2);
        if (atk === undefined || def === undefined) {
          check(undefined);
        } else {
          const relation = atk > def ? '>' : atk < def ? '<' : '=';
          check(condition.includes('Atk ' + relation + ' Def'), atk + ' ' + relation + ' ' + def);
        }
      }
      if (key) {
        check(locations.has(key));
      }
      if (condition.includes('holding ')) {
        check(items?.[mon.heldItem]?.[1] === key);
      }
      if (condition.startsWith('Lv ') || condition.includes('Friendship')) {
        if (mon.species !== 64 && items?.[mon.heldItem]?.[1] === 'everstone') {
          check(false, items[mon.heldItem]?.[0]);
        }
      }
      const period = /\((Day|Dusk|Night|Rain)\)/.exec(condition)?.[1];
      if (period) {
        const time = options.timeOfDay;
        if (period === 'Rain') {
          const weather = options.fieldWeather;
          // Evolution method 35 accepts ordinary rain and thunderstorms only.
          check(weather === undefined ? undefined : weather === 2 || weather === 6);
        } else if (time === undefined || !Number.isInteger(time) || time < 0 || time > 4) {
          check(undefined);
        } else if (period === 'Day' && time === 2 && current.d === 744 && current.f === 1) {
          check(false);
        } else {
          // IsDayPeriodNight includes midnight. Evening also qualifies for ordinary daytime evolutions.
          check(period === 'Dusk' ? time === 2 : time >= 3 === (period === 'Night'));
        }
      }
      return { label: [condition, ...checks].join(' '), missing };
    }
    function visit(current: DexEntry, steps: Array<Step>, atLevel: number, effort: number): void {
      for (const [idx, condition, key, mega] of edges[current.i] ?? []) {
        const target = byIndex[idx];
        if (
          !target ||
          mega ||
          target.m ||
          target.d === mon.species ||
          !branchMatches(mon, current, target) ||
          steps.some((step) => step.target.d === target.d)
        ) {
          continue;
        }
        if ((condition.includes('♂') && gender !== 0) || (condition.includes('♀') && gender !== 1)) {
          continue;
        }
        const itemLocation = locations.get(key) ?? '';
        if (key && (options.noItems || (options.itemsOnHand && !itemLocation))) {
          continue;
        }
        const threshold = /^Lv (\d+)\b/.exec(condition);
        const levelUp = condition.startsWith('Lv ') || condition.includes('Friendship');
        const nextLevel = levelUp ? Math.max(atLevel + 1, Number(threshold?.[1] ?? 0)) : atLevel;
        const gap = nextLevel - level;
        const requirement = requirements(current, condition, nextLevel, key);
        if (nextLevel > 100 || (options.fiveLevels && (gap > 5 || !levelUp || requirement.missing))) {
          continue;
        }
        const path = [...steps, { target, condition: requirement.label, itemLocation }];
        const cost = effort + (requirement.missing ? 101 : 0) + nextLevel - atLevel;
        if (!registered(target.d)) {
          paths.push({ ...base, target, steps: path, copies: 1, level, gap: gap || undefined, effort: cost });
          if (options.living) {
            continue;
          }
        }
        visit(target, path, nextLevel, cost);
      }
    }
    visit(source, [], level, 0);
    const intermediates = new Set(paths.flatMap((path) => path.steps.slice(0, -1).map((step) => step.target.d)));
    const leaves = new Set(paths.flatMap(({ target }) => (intermediates.has(target.d) ? [] : [target.d])));
    // Nincada can yield both Ninjask and Shedinja in one evolution.
    if (leaves.has(291) && leaves.has(292)) {
      leaves.delete(292);
    }
    for (const path of paths) {
      path.copies = leaves.size;
      suggestions.push(path);
    }
  }
  suggestions.sort((a, b) => a.effort - b.effort || a.target.d - b.target.d || b.level - a.level);
  const currentForms = options.living
    ? new Set(located.flatMap(({ mon }) => (mon.egg ? [] : [mon.species + '-' + mon.form])))
    : ownedForms;
  const breeding = planBreeding(located, registered, forms, byIndex, edges, items, locations, options, currentForms);
  return { suggestions, breeding };
}

export function planCatchRoute<T extends { missing: Array<number> }>(zones: ReadonlyArray<T>): Array<T> {
  const stops: Array<T> = [];
  const covered = new Set<number>();
  let remaining = [...zones];
  while (remaining.length) {
    const next = remaining.reduce((best, row) => (row.missing.length > best.missing.length ? row : best));
    if (!next.missing.length) {
      break;
    }
    stops.push(next);
    for (const id of next.missing) {
      covered.add(id);
    }
    remaining = remaining
      .filter((row) => row !== next)
      .map((row) => ({ ...row, missing: row.missing.filter((id) => !covered.has(id)) }))
      .filter((row) => row.missing.length);
  }
  return stops;
}
