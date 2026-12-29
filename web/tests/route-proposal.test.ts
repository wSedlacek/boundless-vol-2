import { expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { draft, readProposal, preview } from '../src/lib/route-proposal';
import type { Route } from '../src/lib/route-proposal';
import type { DexEntry } from '../src/lib/types';

const routes: Route[] = JSON.parse(
  readFileSync(new URL('../../data/unwritten/base/trainers_routes.json', import.meta.url), 'utf8'),
).trainers;
test('every active team round trips with its map ID and all Challenge overrides', () => {
  let variants = 0;
  for (const route of routes.filter((t) => t.role !== 'unused_placeholder')) {
    for (const alternate of route.challenge ? [false, true] : [false]) {
      const team = draft(route, alternate);
      expect(readProposal(JSON.stringify(team), routes)).toEqual(team);
      if (alternate) {
        variants++;
      }
    }
  }
  expect(variants).toBe(60);
});
test('paired edits cannot replace script metadata or mutate the ordinary party', () => {
  const route = routes.find((t) => t.id === 181)!;
  const input = draft(route, true);
  input.pokemon[0]!.moves[0] = 'Tackle';
  expect(route.pokemon[0]!.moves[0]).not.toBe('Tackle');
  expect(() => readProposal(JSON.stringify({ ...input, battle_format: 'Double' }), routes)).toThrow();
  input.pokemon[0]!.level++;
  expect(() => readProposal(JSON.stringify(input), routes)).toThrow();
});
test('preview uses the calculator and ignores status moves', () => {
  const entry = { i: 1, d: 1, n: 'Bulbasaur', t: [11, 3], ab: ['Overgrow'], st: [45, 49, 49, 65, 65, 45] } as DexEntry;
  const result = preview(
    { species: 'Bulbasaur', level: 10, ability: 'Overgrow', moves: ['Tackle', 'Growl'] },
    entry,
    entry,
    { '33': ['Tackle', 0, 1, 40], '45': ['Growl', 0, 0, 0] },
  );
  expect(result.rolls).toHaveLength(1);
  expect(result.rolls[0]).toContain('Tackle');
  expect(result.stats.split(' / ')).toHaveLength(6);
});

test('reordering moves does not create a Challenge team in either direction', () => {
  const route = routes.find((t) => t.id === 181)!;
  for (const alt of [true, false]) {
    const input = draft(route, alt);
    if (alt) {
      delete input.mode;
    } else {
      input.mode = 'Challenge';
    }
    for (const m of input.pokemon) {
      m.moves.reverse();
    }
    expect(() => readProposal(JSON.stringify(input), routes)).toThrow('Change at least one');
  }
});

test('published Challenge strategies protect secondary moves and held items', () => {
  for (const [id, slot, claim] of [
    [738, 1, 'Light Screen'],
    [738, 1, 'Shock Wave'],
    [479, 2, 'Energy Ball'],
    [1020, 1, 'Life Orb'],
  ] as const) {
    const team = draft(
      routes.find((t) => t.id === id)!,
      true,
    );
    const member = team.pokemon[slot]!;
    if (member.item === claim) {
      delete member.item;
    } else {
      member.moves = member.moves.filter((m) => m !== claim);
    }
    expect(() => readProposal(JSON.stringify(team), routes)).toThrow(claim);
  }
});

test('preview distinguishes individual hits, total damage and conditional failures', () => {
  const entry = { i: 572, d: 572, n: 'Minccino', t: [0], ab: ['Skill Link'], st: [55, 50, 40, 75, 40, 40] } as DexEntry;
  const target = { i: 496, d: 496, n: 'Servine', t: [11], ab: ['Overgrow'], st: [60, 60, 75, 83, 60, 75] } as DexEntry;
  const member = draft(
    routes.find((t) => t.id === 252)!,
    true,
  ).pokemon[0]!;
  const moves = {
    541: ['Tail Slap', 0, 1, 25],
    814: ['Dual Wingbeat', 2, 1, 40],
    809: ['Poltergeist', 7, 1, 110],
    660: ['FirstImpression', 6, 1, 100],
  };
  const result = preview(
    { ...member, moves: ['Tail Slap', 'Dual Wingbeat', 'Poltergeist', 'FirstImpression'] },
    entry,
    target,
    moves,
  );
  expect(result.rolls[0]).toMatch(/per hit .*total \(5 hits\)/);
  const values = result.rolls[0]!.match(/\d+\.\d/g)!.map(Number);
  expect(Math.abs(values[2]! - values[0]! * 5)).toBeLessThan(0.31);
  expect(Math.abs(values[3]! - values[1]! * 5)).toBeLessThan(0.31);
  expect(result.rolls[1]).toContain('total (2 hits)');
  expect(result.rolls[2]).toContain('fails against an itemless target');
  expect(result.rolls[3]).toContain('on entry only');
  const kick = preview({ ...member, moves: ['Triple Kick'] }, entry, target, { 167: ['Triple Kick', 1, 1, 20] });
  expect(kick.rolls[0]).toMatch(/% \/ .*% \/ .*% .*total \(3 hits\)/);
  expect(preview({ ...member, ability: 'Cute Charm' }, entry, target, moves).rolls[0]).toContain('total (2–5 hits)');
});
