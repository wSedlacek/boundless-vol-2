// Pure PC Storage Box Inspector helpers (40-Box grid layout, filtering, sorting & summaries)

export interface StoredBoxMon {
  species: number;
  form?: number;
  slot: number;
  level?: number;
  gender?: number | string | null;
  shiny?: boolean;
  egg?: boolean;
  nickname?: string;
  heldItem?: number;
  ability?: number | null;
  nature?: number;
  ivs?: Array<number>;
  evs?: Array<number>;
  moves?: Array<number>;
  _box: number;
  _bname: string;
}

export interface BoxEntry {
  name?: string;
  mons?: Array<Omit<StoredBoxMon, '_box' | '_bname'>>;
}

export interface BoxSummaryStats {
  totalStored: number;
  occupiedBoxes: number;
  totalBoxes: number;
  shinies: number;
  eggs: number;
  holdingItem: number;
  perBoxCounts: Array<number>;
}

export type BoxSortMode = 'box' | 'dex' | 'level' | 'name' | 'ivs' | 'shiny';

export interface BoxFilterOptions {
  boxFilter: string; // 'all' or box index string '0'..'39'
  query: string;
  typeIdx: number; // -1 = all
  shinyOnly: boolean;
  itemOnly: boolean;
  eggFilter: 'all' | 'hide' | 'only';
  minPerfectIvs: number; // 0 = any, 3, 4, 5, 6
  sort: BoxSortMode;
}

export interface BoxMonLookup {
  name: string;
  types: Array<number>;
  itemName: string;
  abilityName: string;
  moveNames: Array<string>;
}

export function flattenBoxes(
  boxes: Record<number, BoxEntry> | Array<BoxEntry> | undefined,
  totalBoxes = 40,
): {
  allMons: Array<StoredBoxMon>;
  stats: BoxSummaryStats;
} {
  const allMons: Array<StoredBoxMon> = [];
  const perBoxCounts: Array<number> = [];
  let occupiedBoxes = 0;
  let shinies = 0;
  let eggs = 0;
  let holdingItem = 0;

  for (let bi = 0; bi < totalBoxes; bi++) {
    const b = boxes ? (boxes as Record<number, BoxEntry>)[bi] : undefined;
    const mons = b && Array.isArray(b.mons) ? b.mons : [];
    perBoxCounts.push(mons.length);

    if (mons.length > 0) {
      occupiedBoxes++;
    }

    const bname = b?.name || `Box ${bi + 1}`;

    for (const m of mons) {
      if (m.shiny) {
        shinies++;
      }

      if (m.egg) {
        eggs++;
      }

      if (m.heldItem && m.heldItem > 0) {
        holdingItem++;
      }

      allMons.push(Object.assign({ _box: bi, _bname: bname }, m));
    }
  }

  return {
    allMons,
    stats: {
      totalStored: allMons.length,
      occupiedBoxes,
      totalBoxes,
      shinies,
      eggs,
      holdingItem,
      perBoxCounts,
    },
  };
}

export function countPerfectIvs(ivs?: Array<number>): number {
  if (!Array.isArray(ivs)) {
    return 0;
  }

  let c = 0;

  for (let i = 0; i < Math.min(6, ivs.length); i++) {
    if (ivs[i] === 31) {
      c++;
    }
  }

  return c;
}

export function sumIvs(ivs?: Array<number>): number {
  if (!Array.isArray(ivs)) {
    return 0;
  }

  let total = 0;

  for (let i = 0; i < Math.min(6, ivs.length); i++) {
    total += Number(ivs[i] || 0);
  }

  return total;
}

export function filterAndSortBoxMons(
  allMons: Array<StoredBoxMon>,
  opts: BoxFilterOptions,
  resolve: (m: StoredBoxMon) => BoxMonLookup,
): Array<StoredBoxMon> {
  const q = (opts.query || '').trim().toLowerCase();
  let list = opts.boxFilter === 'all' ? [...allMons] : allMons.filter((m) => String(m._box) === opts.boxFilter);

  if (opts.shinyOnly) {
    list = list.filter((m) => !!m.shiny);
  }

  if (opts.itemOnly) {
    list = list.filter((m) => !!(m.heldItem && m.heldItem > 0));
  }

  if (opts.eggFilter === 'hide') {
    list = list.filter((m) => !m.egg);
  } else if (opts.eggFilter === 'only') {
    list = list.filter((m) => !!m.egg);
  }

  if (opts.minPerfectIvs > 0) {
    list = list.filter((m) => countPerfectIvs(m.ivs) >= opts.minPerfectIvs);
  }

  if (opts.typeIdx >= 0 || q) {
    list = list.filter((m) => {
      const info = resolve(m);

      if (opts.typeIdx >= 0 && !info.types.includes(opts.typeIdx)) {
        return false;
      }

      if (q) {
        const hay =
          `${info.name} ${m.nickname || ''} #${m.species} ${info.itemName} ${info.abilityName} ${info.moveNames.join(' ')} ${m._bname}`.toLowerCase();

        if (!hay.includes(q)) {
          return false;
        }
      }

      return true;
    });
  }

  switch (opts.sort) {
    case 'dex': {
      list.sort((a, b) => (a.egg ? 1 : 0) - (b.egg ? 1 : 0) || a.species - b.species || (a.form || 0) - (b.form || 0));
      break;
    }

    case 'level': {
      list.sort((a, b) => (b.level || 0) - (a.level || 0) || a.species - b.species);
      break;
    }

    case 'name': {
      return list
        .map((mon) => ({ mon, name: resolve(mon).name }))
        .sort((a, b) => a.name.localeCompare(b.name) || (b.mon.level || 0) - (a.mon.level || 0))
        .map((row) => row.mon);
    }
    case 'ivs': {
      return list
        .map((mon) => ({ mon, total: sumIvs(mon.ivs), perfect: countPerfectIvs(mon.ivs) }))
        .sort((a, b) => b.total - a.total || b.perfect - a.perfect || (b.mon.level || 0) - (a.mon.level || 0))
        .map((row) => row.mon);
    }

    case 'shiny': {
      list.sort((a, b) => (b.shiny ? 1 : 0) - (a.shiny ? 1 : 0) || a._box - b._box || (a.slot || 0) - (b.slot || 0));
      break;
    }

    case 'box':
    default: {
      list.sort((a, b) => a._box - b._box || (a.slot || 0) - (b.slot || 0));
      break;
    }
  }

  return list;
}

export function buildSingleBoxGrid(mons: Array<StoredBoxMon>, boxIdx: number): Array<StoredBoxMon | null> {
  const slots: Array<StoredBoxMon | null> = Array(30).fill(null);

  for (const m of mons) {
    if (m._box !== boxIdx) {
      continue;
    }

    const s = Number(m.slot);

    if (Number.isInteger(s) && s >= 0 && s < 30 && !slots[s]) {
      slots[s] = m;
    }
  }

  return slots;
}
