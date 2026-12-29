import { getUnwrittenSpeciesMeta, displaySpeciesName, UNWRITTEN_JOHTO_ROUTES } from '../src/lib/unwritten-walkthrough';
import { campaignStory } from '../src/lib/campaign-milestones';
import { plannerGyms, plannerGymIndex } from '../src/lib/planner-gyms';
import { LEVEL_CAP_ROWS, capFor } from '../src/lib/level-caps-data';
import { expect, test } from 'bun:test';
import { openingAdvice, remainingChance, remainingPrizes } from '../src/lib/campaign-planner';
import campaign from '../../research/snapshots/campaign_snapshot.json';

const next = (rows: ReturnType<typeof campaignStory>) => rows.find((r) => !r.done)?.anchor;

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

test('trilogy encounter plans split the two Unova journeys and follow the selected starter', () => {
  const gyms = plannerGyms('unwritten', 'snivy');
  expect(gyms).toHaveLength(24);
  expect(gyms.slice(0, 8).every((g) => g.answers.length > 0 && g.anchor && g.reward)).toBe(true);
  expect(gyms[0]!.answers.filter((a) => a.method.startsWith('Gift')).map((a) => a.species)).toEqual(['Panpour']);
  expect(gyms[0]!.seasons[0]!['Route 1']).toBeCloseTo(0.3);
  expect(gyms[0]!.seasons[0]!['Route 2']).toBeCloseTo(0.3);
  expect(gyms[0]!.answers.some((a) => a.area === 'Dreamyard' && !a.method.startsWith('Gift'))).toBe(false);
  for (const gym of gyms) {
    expect(new Set(gym.answers.map((a) => a.species)).size).toBeGreaterThanOrEqual(3);
  }
  const later = new Set(gyms.slice(8, 16).flatMap((g) => g.answers.flatMap((a) => [a.species, a.recruit])));
  for (const gym of gyms.slice(0, 8)) {
    expect(gym.answers.filter((a) => later.has(a.species) || later.has(a.recruit))).toEqual([]);
  }
  expect(gyms[2]!.answers.some((a) => a.area === 'Route 4')).toBe(false);
  expect(gyms[3]!.answers.some((a) => a.recruit === 'Baltoy' && a.area === 'Relic Castle Entrance')).toBe(true);
  expect(gyms[11]!.answers.some((a) => a.recruit === 'Sandile' && a.area === 'Desert Resort')).toBe(false);
  expect(gyms[11]!.answers.some((a) => a.recruit === 'Sandile' && a.area === 'Route 4')).toBe(true);
  expect(gyms[11]!.answers.some((a) => a.recruit === 'Sandile' && a.area === 'Desert Resort (Inner)')).toBe(true);
  expect(gyms[16]!.name).toBe('III · Morty');
  expect(gyms[16]!.answers.some((a) => a.method === 'Surf')).toBe(false);
  // Rosa starts Act III with a new team, so Unova catches cannot answer a Johto leader.
  const johto = new Set(UNWRITTEN_JOHTO_ROUTES.map((route) => route.name.replace(/ \(.*$/, '')));
  for (const area of gyms.slice(16).flatMap((g) => g.answers.map((a) => a.area))) {
    expect([...johto].some((name) => name.startsWith(area))).toBe(true);
  }
  expect(gyms[11]!.seasons[0]!['Route 4']).toBeCloseTo(0.09);
  expect(plannerGyms('unwritten', 'none').length).toBe(24);
  expect(plannerGymIndex('unwritten', 0)).toBe(0);
  expect(plannerGymIndex('unwritten', 10)).toBe(8);
  expect(plannerGymIndex('unwritten', 19)).toBe(16);
  expect(plannerGymIndex('unwritten', 20)).toBe(16);
  expect(plannerGymIndex('unwritten', 27)).toBe(23);
  expect(plannerGymIndex('unwritten', -1)).toBe(23);
  expect(plannerGymIndex('unwritten', 11)).toBe(9);
  for (const gym of gyms) {
    expect(gym.seasons).toHaveLength(4);
    for (const rolls of gym.seasons) {
      expect(Object.values(rolls).every((p) => p > 0 && p <= 1)).toBe(true);
    }
  }
});

test('story objectives run all three acts back-to-back before unified postgame', () => {
  const ctx = {
    unovaBadgeMask: 0,
    johtoBadgeMask: 0,
    firstLeague: false,
    johtoLeague: false,
    activeFlags: new Set<number>(),
    workVars: {},
    rematchComplete: false,
  };
  const before = { era: 'bw1', bw1Completed: false } as const;
  expect(next(campaignStory(ctx, 'unwritten', [], null, {}))).toBe('v3-ch-1');
  expect(next(campaignStory(ctx, 'unwritten', [], null, {}))).toBe('v3-ch-1');
  expect(next(campaignStory(ctx, 'unwritten', [{ earned: true }], before, {}))).toBe('v3-ch-2');
  expect(
    next(
      campaignStory(
        ctx,
        'unwritten',
        Array.from({ length: 8 }, () => ({ earned: true })),
        before,
        {},
      ),
    ),
  ).toBe('v3-ch-8');
  expect(next(campaignStory(ctx, 'unwritten', [], before, { 'boss:bw1_climax_ghetsis': true }))).toBe('ch-1');
  expect(next(campaignStory(ctx, 'unwritten', [], { era: 'bw2', bw1Completed: true }, {}))).toBe('ch-1');
  const postAct2 = campaignStory(ctx, 'unwritten', [], { era: 'bw2', bw1Completed: true, irisCleared: true }, {});
  expect(next(postAct2)).toBe('v3-a3-1');
  expect(postAct2.slice(-6).map((m) => m.anchor)).toEqual([
    'boss-shauntal',
    'ch-10',
    'ch-10',
    'v3-ch-9',
    'ch-13',
    'boss-red',
  ]);
});

test('all planner recruits link to their own Pokédex form', () => {
  const names = new Set(
    plannerGyms('unwritten', 'none').flatMap((gym) =>
      gym.answers.flatMap((answer) => [answer.species, answer.recruit]),
    ),
  );
  for (const name of names) {
    expect(getUnwrittenSpeciesMeta(name)?.i).toBeGreaterThan(0);
  }
  expect(displaySpeciesName("Farfetch'd:1")).toBe("Galarian Farfetch'd");
  expect(getUnwrittenSpeciesMeta("Farfetch'd:1")?.i).toBe(1276);
});
