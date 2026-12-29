import { locations } from '../../../../data/unwritten/base/encounters.json';
import { getLang } from '../i18n';
import { lookupInstantTranslation } from '../i18n-content';
import type { DexEntry } from '../types';

interface Slot {
  species: string;
  min: number;
  max: number;
}
type Methods = Record<string, Array<Slot>>;
interface Location {
  enc_id: number;
  methods: Methods;
  season_methods?: Record<string, Methods>;
}
const byId = new Map<number, Location>();
for (const location of locations) {
  byId.set(location.enc_id, location);
}
const weights = { grass: [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1], surf: [60, 30, 5, 4, 1], rod: [40, 40, 15, 4, 1] };
const icons: Record<string, string> = {
  grass: '🌱',
  dark_grass: '🌿',
  shimmering_grass: '✨🌱',
  surf: '🌊',
  rippling_surf: '✨🌊',
  super_rod: '🎣',
  rippling_rod: '✨🎣',
};
const labels: Record<string, string> = {
  grass: 'GRASS',
  dark_grass: 'DARK GRASS',
  shimmering_grass: 'SHIMMER',
  surf: 'SURF',
  rippling_surf: 'RIPPLE SURF',
  super_rod: 'Super Rod',
  rippling_rod: 'RIPPLE ROD',
};
const seasons = ['🌸', '☀️', '🍂', '❄️'];
export function catchDetails(id: number, season: number, p: DexEntry): string {
  const area = byId.get(id);
  if (!area) {
    return '';
  }
  const results = new Map<string, string>();
  for (const index of season < 0 ? [0, 1, 2, 3] : [season]) {
    const methods = { ...area.methods, ...area.season_methods?.[index] };
    for (const [method, slots] of Object.entries(methods)) {
      const rates = method.endsWith('rod') ? weights.rod : method.endsWith('surf') ? weights.surf : weights.grass;
      let chance = 0;
      let min = 100;
      let max = 0;
      slots.forEach((slot, i) => {
        if (
          slot.species === p.rx ||
          slot.species === p.n ||
          (slot.species === 'Nidoran♀' && p.d === 29) ||
          (slot.species === 'Nidoran♂' && p.d === 32)
        ) {
          chance += rates[i] ?? 0;
          min = Math.min(min, slot.min);
          max = Math.max(max, slot.max);
        }
      });
      if (!chance) {
        continue;
      }
      const lang = getLang();
      const label = labels[method] ?? method;
      const detail =
        (icons[method] ?? method) +
        ' ' +
        (lang === 'en' ? label : (lookupInstantTranslation(label, lang) ?? label)) +
        ' Lv ' +
        min +
        (max === min ? '' : '–' + max) +
        ' · ' +
        chance +
        '%';
      results.set(detail, (results.get(detail) ?? '') + seasons[index]);
    }
  }
  return [...results].map(([detail, when]) => (when === seasons.join('') ? detail : when + ' ' + detail)).join(' / ');
}
