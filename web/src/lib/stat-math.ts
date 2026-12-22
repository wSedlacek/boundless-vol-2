import { normalizeKey } from './text-utils';
import { required } from './required';

export const NATURE_LIST = [
  'Hardy',
  'Lonely',
  'Brave',
  'Adamant',
  'Naughty',
  'Bold',
  'Docile',
  'Relaxed',
  'Impish',
  'Lax',
  'Timid',
  'Hasty',
  'Serious',
  'Jolly',
  'Naive',
  'Modest',
  'Mild',
  'Quiet',
  'Bashful',
  'Rash',
  'Calm',
  'Gentle',
  'Sassy',
  'Careful',
  'Quirky',
] as const;

// Gen 5 nature_id -> [plusDispIdx, minusDispIdx] in [HP, Atk, Def, SpA, SpD, Spe]
export const G5_NAT_DISP = [1, 2, 5, 3, 4] as const;

// Gen 5 / Boundless Black 2 internal type indices (matches guide TYPES & TYPE_EFF)
export const TYPE_ID = {
  Normal: 0,
  Fighting: 1,
  Flying: 2,
  Poison: 3,
  Ground: 4,
  Rock: 5,
  Bug: 6,
  Ghost: 7,
  Steel: 8,
  Fire: 9,
  Water: 10,
  Grass: 11,
  Electric: 12,
  Psychic: 13,
  Ice: 14,
  Dragon: 15,
  Dark: 16,
  Fairy: 17,
} as const;

export const TYPE_CHART: ReadonlyArray<readonly number[]> = [
  // Nor,Fig,Fly,Poi,Gro,Roc,Bug,Gho,Ste,Fir,Wat,Gra,Ele,Psy,Ice,Dra,Dar,Fai
  [1, 1, 1, 1, 1, 0.5, 1, 0, 0.5, 1, 1, 1, 1, 1, 1, 1, 1, 1], // 0 Normal
  [2, 1, 0.5, 0.5, 1, 2, 0.5, 0, 2, 1, 1, 1, 1, 0.5, 2, 1, 2, 0.5], // 1 Fighting
  [1, 2, 1, 1, 1, 0.5, 2, 1, 0.5, 1, 1, 2, 0.5, 1, 1, 1, 1, 1], // 2 Flying
  [1, 1, 1, 0.5, 0.5, 0.5, 1, 0.5, 0, 1, 1, 2, 1, 1, 1, 1, 1, 2], // 3 Poison
  [1, 1, 0, 2, 1, 2, 0.5, 1, 2, 2, 1, 0.5, 2, 1, 1, 1, 1, 1], // 4 Ground
  [1, 0.5, 2, 1, 0.5, 1, 2, 1, 0.5, 2, 1, 1, 1, 1, 2, 1, 1, 1], // 5 Rock
  [1, 0.5, 0.5, 0.5, 1, 1, 1, 0.5, 0.5, 0.5, 1, 2, 1, 2, 1, 1, 2, 0.5], // 6 Bug
  [0, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 2, 1, 1, 0.5, 1], // 7 Ghost
  [1, 1, 1, 1, 1, 2, 1, 1, 0.5, 0.5, 0.5, 1, 0.5, 1, 2, 1, 1, 2], // 8 Steel
  [1, 1, 1, 1, 1, 0.5, 2, 1, 2, 0.5, 0.5, 2, 1, 1, 2, 0.5, 1, 1], // 9 Fire
  [1, 1, 1, 1, 2, 2, 1, 1, 1, 2, 0.5, 0.5, 1, 1, 1, 0.5, 1, 1], // 10 Water
  [1, 1, 0.5, 0.5, 2, 2, 0.5, 1, 0.5, 0.5, 2, 0.5, 1, 1, 1, 0.5, 1, 1], // 11 Grass
  [1, 1, 2, 1, 0, 1, 1, 1, 1, 1, 2, 0.5, 0.5, 1, 1, 0.5, 1, 1], // 12 Electric
  [1, 2, 1, 2, 1, 1, 1, 1, 0.5, 1, 1, 1, 1, 0.5, 1, 1, 0, 1], // 13 Psychic
  [1, 1, 2, 1, 2, 1, 1, 1, 0.5, 0.5, 0.5, 2, 1, 1, 0.5, 2, 1, 1], // 14 Ice
  [1, 1, 1, 1, 1, 1, 1, 1, 0.5, 1, 1, 1, 1, 1, 1, 2, 1, 0], // 15 Dragon
  [1, 0.5, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 2, 1, 1, 0.5, 0.5], // 16 Dark
  [1, 2, 1, 0.5, 1, 1, 1, 1, 0.5, 0.5, 1, 1, 1, 1, 1, 2, 2, 1], // 17 Fairy
];

export const STAT_LABELS = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'] as const;

export function getNatureMultipliers(natId: number): { plus: number; minus: number; label: string } {
  const safe = Number.isFinite(natId) ? Math.max(0, Math.min(24, Math.floor(natId))) : 0;
  const p5 = Math.floor(safe / 5);
  const m5 = safe % 5;

  if (p5 === m5) {
    return { plus: -1, minus: -1, label: 'Neutral' };
  }

  const plus = required(G5_NAT_DISP[p5]);
  const minus = required(G5_NAT_DISP[m5]);

  return { plus, minus, label: `+${STAT_LABELS[plus]} / −${STAT_LABELS[minus]}` };
}

const natureIds = new Map<string, number>();
for (const [id, name] of NATURE_LIST.entries()) {
  natureIds.set(name, id);
  natureIds.set(normalizeKey(name), id);
}

export function findNatureId(nameOrId: string | number | null | undefined): number {
  if (typeof nameOrId === 'number' && Number.isFinite(nameOrId)) {
    return Math.max(0, Math.min(24, Math.floor(nameOrId)));
  }

  const name = String(nameOrId || '');
  return natureIds.get(name) ?? natureIds.get(normalizeKey(name)) ?? 0;
}

export function calcRawStat(base: number, lv: number, iv: number, ev: number, isHp: boolean, natMult = 1): number {
  const cLv = Math.max(1, Math.min(100, Math.floor(lv || 50)));
  const cIv = Math.max(0, Math.min(31, Math.floor(iv ?? 31)));
  const cEv = Math.max(0, Math.min(252, Math.floor(ev ?? 0)));

  if (isHp) {
    if (base === 1) {
      return 1;
    }

    return Math.floor(((2 * base + cIv + Math.floor(cEv / 4)) * cLv) / 100) + cLv + 10;
  }

  const raw = Math.floor(((2 * base + cIv + Math.floor(cEv / 4)) * cLv) / 100) + 5;

  return Math.max(1, Math.floor(raw * natMult));
}
