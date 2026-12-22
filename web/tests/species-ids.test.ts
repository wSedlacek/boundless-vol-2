import { expect, test } from 'bun:test';
import { personalIndexToNationalDex, romSpeciesToNationalDex, wireSpeciesToNationalDex } from '../src/lib/species-ids';
import type { DexEntry } from '../src/lib/types';
import { loadDex, loadProfileData } from './fixtures';

const extNationalDex = loadProfileData().sidToNat ?? [];
const baseForms = loadDex().filter((entry) => !entry.f);

test('every base form converts to the National Dex number the guide shows', () => {
  expect(baseForms).toHaveLength(1025);
  for (const entry of baseForms) {
    const romSpecies = Number.parseInt(entry.s, 10);
    expect(entry.i).toBe(romSpecies);
    expect(romSpeciesToNationalDex(romSpecies, extNationalDex)).toBe(entry.d);
  }
});

test('LiveSync species keep National Dex numbers and convert the rest', () => {
  expect(wireSpeciesToNationalDex(710, extNationalDex)).toBe(710);
  expect(wireSpeciesToNationalDex(1025, extNationalDex)).toBe(1025);
  expect(wireSpeciesToNationalDex(1085, extNationalDex)).toBe(1025);
  expect(wireSpeciesToNationalDex(1086, extNationalDex)).toBe(0);
});

test('a personalIndex above 649 needs its dex entry', () => {
  const byPersonalIndex: Record<number, DexEntry> = Object.fromEntries(baseForms.map((entry) => [entry.i, entry]));
  expect(personalIndexToNationalDex(710, byPersonalIndex)).toBe(656);
  expect(personalIndexToNationalDex(710, {})).toBe(0);
  expect(personalIndexToNationalDex(25, {})).toBe(25);
});
