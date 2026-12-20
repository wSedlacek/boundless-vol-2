import { readFileSync } from 'node:fs';
import { expect, test } from 'bun:test';
import { giftRowTarget, giftTargets } from '../src/lib/atlas-gifts';
import meta from '../src/generated/meta.json';

test('the starter legend jumps to the shared choice card without a tracker checkbox', () => {
  expect(giftRowTarget('hiZonePin(427,0,true)')).toBe('gift-choice-unova-starter');
  expect(giftRowTarget('hiZonePin(427,1,true)')).toBeFalsy();
});

const readPublicJson = (path: string) =>
  JSON.parse(readFileSync(new URL(`../public/${path}`, import.meta.url), 'utf8'));

test('gift jumps match the packed map pins and guide anchors', async () => {
  const { MAPS_META } = await readPublicJson(meta.data.core);
  const anchors = await readPublicJson(meta.data.idMap);

  const gifts = Object.entries(MAPS_META).flatMap(([zone, map]: [string, any]) =>
    (map.p ?? []).flatMap((pin: { l: string }, index: number) =>
      pin.l?.startsWith('Gift:') ? [`${zone}:${index}`] : [],
    ),
  );

  expect(Object.keys(giftTargets).sort((a, b) => a.localeCompare(b))).toEqual(gifts.sort((a, b) => a.localeCompare(b)));

  for (const target of Object.values(giftTargets)) {
    expect(anchors[target]).toBeTruthy();
  }
});
