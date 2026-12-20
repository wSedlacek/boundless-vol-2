import { LEVEL_CAP_ROWS, capFor } from '../src/lib/level-caps-data';
import { expect, test } from 'bun:test';
import { openingAdvice, remainingChance, remainingPrizes } from '../src/lib/campaign-planner';
import campaign from '../../research/snapshots/campaign_snapshot.json';

test('one catch per area, including previously used locations', () => {
  expect(campaign.gyms).toHaveLength(16);
  for (const gym of campaign.gyms) {
    expect(gym.seasons).toHaveLength(4);
  }
  const grass = campaign.gyms[0]!.seasons[0]! as Record<string, number>;
  expect(remainingChance(grass, new Set())).toBeCloseTo(0.67, 6);
  expect(remainingChance(grass, new Set(['Floccesy Ranch']))).toBeCloseTo(0.4, 6);
  expect(remainingChance(grass, new Set(Object.keys(grass)))).toBe(0);
});

const schoolPrizes = (won: number) =>
  remainingPrizes((id) => id === won).filter((r) => r.name.includes('Shauna') && r.prize === 'Oran Berry');

test('one school reward across the three starter branches', () => {
  expect(schoolPrizes(0)).toHaveLength(1);
  for (const id of [817, 818, 819]) {
    expect(schoolPrizes(id)).toHaveLength(0);
  }
});

test('starter tips use owned catches and respect used areas', () => {
  const team = new Set(['Tepig']);
  const used = new Set(['Route 19']);
  expect(openingAdvice(team, used)).toEqual([]);
  team.add('Smoliv');
  expect(openingAdvice(team, used).join(' ')).toContain('Switch Smoliv');
});

test('all guide ceilings agree with the campaign, including variable Johto badge order', () => {
  expect(LEVEL_CAP_ROWS.map((row) => [capFor(row, 'normal'), capFor(row, 'challenge')])).toEqual(campaign.caps);
  for (const row of LEVEL_CAP_ROWS) {
    expect(capFor(row, 'easy')).toBeNull();
  }
});

test('inherited rewards survive name collisions and track individual wins', () => {
  const prizes = remainingPrizes(() => false);
  expect(prizes).toHaveLength(campaign.prizes.length - 2);
  expect(prizes.some((r) => !r.location)).toBe(true);
  expect(remainingPrizes((id) => id === 1)).toEqual(prizes.filter((r) => r.id !== 1));
});
