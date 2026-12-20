import { describe, expect, test } from 'bun:test';
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { readGuideEngineSource } from './fixtures';

const webRoot = resolve(import.meta.dirname, '..');

function loadMapsMeta() {
  const coreName = readdirSync(resolve(webRoot, 'public/data')).find(
    (name) => name.startsWith('core.') && name.endsWith('.json'),
  );
  if (!coreName) {
    throw new Error('Missing packed MAPS_META core JSON');
  }
  return JSON.parse(readFileSync(resolve(webRoot, 'public/data', coreName), 'utf8')).MAPS_META as Record<
    string,
    { t?: string; ba?: string; fl?: Array<{ z: number; l: string }> }
  >;
}

describe('gym floor toggle', () => {
  test('walkthrough gym layouts hide floors that already have their own inline maps', () => {
    const src = readGuideEngineSource();
    expect(src).toContain('function _mapAlreadyInlineInGuide');
    expect(src).toContain('MAPS_META[String(zid)]?.ba');
    expect(src).toContain('_interiorNavHtml(renderZid, true)');
    expect(src).toContain('const nh = _interiorNavHtml(zid);');
  });

  test('multi-floor gym groups already render every floor as a walkthrough layout', () => {
    const maps = loadMapsMeta();
    const seen = new Set<string>();
    for (const [zid, map] of Object.entries(maps)) {
      if (!map.ba || !map.fl || map.fl.length < 2) {
        continue;
      }
      const key = map.fl
        .map((floor) => floor.z)
        .sort((a, b) => a - b)
        .join(',');
      if (seen.has(key)) {
        continue;
      }
      seen.add(key);
      for (const floor of map.fl) {
        expect(maps[String(floor.z)]?.ba, `${map.t} floor ${floor.l} (${floor.z})`).toBe(map.ba);
      }
      expect(maps[zid]?.ba).toBe(map.ba);
    }
    expect(seen.size).toBeGreaterThan(0);
  });

  test('non-gym multi-floor buildings keep floor maps off the walkthrough', () => {
    const maps = loadMapsMeta();
    const battleCompany = maps['44'];
    expect(battleCompany?.fl?.map((floor) => floor.z)).toEqual([44, 45, 46]);
    for (const floor of battleCompany?.fl || []) {
      expect(maps[String(floor.z)]?.ba).toBeUndefined();
    }
  });
});
