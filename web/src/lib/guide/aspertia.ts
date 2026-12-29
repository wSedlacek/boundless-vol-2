import type { Starter } from '../types';

export const aspertia = {
  snivy: {
    label: 'Chikorita',
    slug: 'chikorita',
    mid: 'Bayleef',
    midSlug: 'bayleef',
    finalSlug: 'meganium',
    spr: '152_f0',
    evolved: 'Meganium',
  },
  tepig: {
    label: 'Torchic',
    slug: 'torchic',
    mid: 'Combusken',
    midSlug: 'combusken',
    finalSlug: 'blaziken',
    spr: '255_f0',
    evolved: 'Blaziken',
  },
  oshawott: {
    label: 'Froakie',
    slug: 'froakie',
    mid: 'Frogadier',
    midSlug: 'frogadier',
    finalSlug: 'greninja',
    spr: '710_f0',
    evolved: 'Greninja',
  },
} as const;

export function aspertiaSlot(value: string): Starter {
  for (const slot of ['snivy', 'tepig', 'oshawott'] as const) {
    if (aspertia[slot].label.toLowerCase() === value) {
      return slot;
    }
  }
  return 'none';
}

export function usesAspertia(group?: string) {
  return !group && typeof document !== 'undefined' && document.documentElement.dataset['edition'] === 'unwritten';
}

const partners = Object.values(aspertia).map(({ label }) => label);

export function aspertiaText(text: string) {
  return text
    .replaceAll('Snivy / Tepig / Oshawott', partners.join(' / '))
    .replaceAll('Snivy, Tepig, or Oshawott', `${partners[0]}, ${partners[1]}, or ${partners[2]}`);
}
