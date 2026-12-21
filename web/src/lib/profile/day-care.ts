import breedingForms from './breeding-forms.json';
import type { DexEntry, EvoEdge, PfData } from '../types';
import { normalizeMonGender } from './battle-wire';
import type { DexPlanOptions } from './dex-planner';
import type { ParsedMon } from './save-parser';

// National baby species -> bag item ID. Without Incense the next stage hatches.
const incense = new Map([
  [298, 254],
  [360, 255],
  [406, 318],
  [433, 320],
  [438, 315],
  [439, 314],
  [440, 319],
  [446, 316],
  [458, 317],
]);

const fixedGender = new Map([
  [0, 0],
  [254, 1],
  [255, 2],
]);

interface Parent {
  entry: DexEntry;
  location: string;
  gender: number;
  heldItem: number;
}

interface BreedingPlan {
  target: DexEntry;
  parent: Parent;
  partner: Parent | undefined;
  item: string;
  itemLocation: string;
  removeItem: boolean;
  score: number;
  split: boolean;
}

interface Offspring {
  species: number;
  form?: number;
  split?: boolean;
  needs?: number;
  exclude?: number;
}

const families: Readonly<Record<string, number[]>> = breedingForms;
const everstone = 229;
function offspring(
  parent: Parent,
  partner: Parent | undefined,
  previous: ReadonlyMap<number, number>,
): Array<Offspring> {
  const { d: species, f: form } = parent.entry;
  const regional = families[species + '-' + form];
  const extended = families[species + '-*'];
  const child = regional?.[0] ?? extended?.[0];
  if (child) {
    if (child === 439) {
      return [
        { species: 439, needs: 314 },
        { species: 122, form: extended?.[1] ?? 0, exclude: 314 },
      ];
    }
    if (extended && extended[2] === child && extended[1]) {
      return [{ species: child, form: extended[1] }];
    }
    return regionalEggs(child, parent, partner);
  }
  if ([412, 413, 422, 423, 550].includes(species)) {
    const id = species === 413 || species === 423 ? species - 1 : species;
    return [{ species: id, form: form ?? 0 }];
  }
  const visited = new Set<number>();
  let base = species;
  while (previous.has(base)) {
    if (visited.has(base)) {
      return [];
    }
    visited.add(base);
    const lower = previous.get(base);
    if (!lower) {
      return [];
    }
    const item = incense.get(lower);
    if (item) {
      return [
        { species: lower, needs: item },
        { species: base, exclude: item },
      ];
    }
    base = lower;
  }
  if (base === 490) {
    return [{ species: 489 }];
  }
  if (base === 29 || base === 32) {
    return [
      { species: 29, split: true },
      { species: 32, split: true },
    ];
  }
  if (base === 313 || base === 314) {
    return [
      { species: 313, split: true },
      { species: 314, split: true },
    ];
  }
  return regionalEggs(base, parent, partner);
}

function regionalEggs(child: number, parent: Parent, partner: Parent | undefined): Array<Offspring> {
  const options: Offspring[] = [{ species: child }];
  for (const holder of [parent, partner]) {
    if (!holder?.entry.f) {
      continue;
    }
    const family = families[holder.entry.d + '-' + holder.entry.f];
    if (family?.[0] !== child || !family[1]) {
      continue;
    }
    options.push({ species: child, form: family[1], needs: everstone });
    if (holder.heldItem === everstone) {
      options[0] = { species: child, exclude: everstone };
    }
  }
  return options;
}

export function planBreeding(
  roster: ReadonlyArray<{ mon: ParsedMon; box: number; location: string }>,
  registered: (id: number) => boolean,
  forms: ReadonlyMap<string, DexEntry>,
  byIndex: Record<number, DexEntry>,
  edges: Record<string, Array<EvoEdge>>,
  items: PfData['itemsById'],
  locations: ReadonlyMap<string, string>,
  options: Partial<DexPlanOptions>,
  ownedForms?: ReadonlySet<string>,
): Array<BreedingPlan> {
  if (options.fiveLevels) {
    return [];
  }
  const previous = new Map<number, number>();
  for (const [index, links] of Object.entries(edges)) {
    const source = byIndex[Number(index)];
    if (!source || source.m) {
      continue;
    }
    for (const [id, , , mega] of links) {
      const child = byIndex[id];
      if (!child || mega || child.m || child.d === source.d) {
        continue;
      }
      const prior = previous.get(child.d);
      previous.set(child.d, prior === undefined || prior === source.d ? source.d : 0);
    }
  }
  const males = new Map<number, Parent>();
  const parents: Array<Parent> = [];
  let ditto: Parent | undefined;
  for (const { mon, box, location } of roster) {
    const entry = forms.get(`${mon.species}-${mon.form}`);
    if (mon.egg || (options.pcOnly && !box) || !entry?.bi || entry.m) {
      continue;
    }
    const groups = [entry.bi[8], entry.bi[9]];
    if (groups.some((g) => g <= 0 || g >= 15)) {
      continue;
    }
    const ratio = entry.bi[6];
    const gender = fixedGender.get(ratio) ?? normalizeMonGender(mon.gender);
    const parent = { entry, location, gender, heldItem: mon.heldItem };
    if (entry.d === 132) {
      ditto ??= parent;
      continue;
    }
    parents.push(parent);
    if (gender === 0) {
      for (const group of groups) {
        if (!males.has(group)) {
          males.set(group, parent);
        }
      }
    }
  }

  const best = new Map<number, BreedingPlan>();
  for (const parent of parents) {
    const { entry } = parent;
    const male = parent.gender === 1 && entry.bi ? (males.get(entry.bi[8]) ?? males.get(entry.bi[9])) : undefined;
    const partner = male ?? ditto;
    for (const { species: id, form = 0, split = false, needs, exclude } of offspring(parent, partner, previous)) {
      const key = id + '-' + form;
      const target = forms.get(key);
      if (!target || (form && ownedForms ? ownedForms.has(key) : registered(id))) {
        continue;
      }
      const removeItem = exclude !== undefined && (parent.heldItem === exclude || partner?.heldItem === exclude);
      const itemId = removeItem ? exclude : needs;
      const info = itemId ? items?.[itemId] : undefined;
      if (itemId && !info) {
        continue;
      }
      const item = info?.[0] ?? '';
      const itemLocation = needs && info ? (locations.get(info[1]) ?? '') : '';
      const missing = needs !== undefined && !itemLocation;
      if ((options.noItems && needs) || (options.itemsOnHand && missing)) {
        continue;
      }
      const score = (partner ? 0 : 4) + (missing ? 2 : 0) + (removeItem ? 1 : 0);
      if (score < (best.get(target.i)?.score ?? Infinity)) {
        best.set(target.i, { target, parent, partner, item, itemLocation, removeItem, score, split });
      }
    }
  }
  return [...best.values()].sort((a, b) => a.score - b.score || a.target.d - b.target.d);
}
