import { describe, expect, test } from 'bun:test';
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { replaceElementWithHtml } from '../src/lib/dom-guards';
import type { ReplaceableElement } from '../src/lib/dom-guards';
import kanto from '../src/lib/unwritten-kanto-world.json';
import sinnoh from '../src/lib/unwritten-sinnoh-world-a.json';
import { UNWRITTEN_KANTO_CHAPTERS } from '../src/lib/unwritten-kanto';
import { UNWRITTEN_SINNOH_CHAPTERS } from '../src/lib/unwritten-sinnoh';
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
  test('each regional leader has an accessible gym entrance in the same chapter', () => {
    const areas = new Map(Object.entries({ ...kanto.areas, ...sinnoh.areas }));
    const frames = new Set([...Object.keys(kanto.frames), ...Object.keys(sinnoh.frames)]);
    const gyms = new Set<string>();
    for (const chapter of [...UNWRITTEN_KANTO_CHAPTERS, ...UNWRITTEN_SINNOH_CHAPTERS]) {
      const entrances = new Set<string>();
      for (const item of chapter.items) {
        if (item.kind !== 'regionalArea') {
          continue;
        }
        const area = areas.get(item.area.name);
        if (!area) {
          continue;
        }
        for (const pin of area.pins) {
          if (pin.k !== 'interior' || pin.c !== 'G') {
            continue;
          }
          expect('targetMap' in pin && area.layers.includes(pin.targetMap), pin.l).toBe(true);
          for (const layer of area.layers) {
            expect(frames.has(layer), layer).toBe(true);
          }
          entrances.add(pin.l);
        }
      }
      for (const item of chapter.items) {
        if (item.kind === 'boss' && item.meta.location.endsWith(' Gym')) {
          expect(entrances.has(item.meta.location), item.meta.location).toBe(true);
          gyms.add(item.meta.location);
        }
      }
    }
    expect(gyms.size).toBe(16);
    expect(sinnoh.areas['Hearthome City'].layers).toEqual(
      expect.arrayContaining(['sinnoh_88', 'sinnoh_89', 'sinnoh_90', 'sinnoh_91']),
    );
    expect(sinnoh.areas['Canalave City'].layers).toEqual(
      expect.arrayContaining(['sinnoh_35', 'sinnoh_614', 'sinnoh_615', 'sinnoh_616']),
    );
  });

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

  test('replaceElementWithHtml replaces DocumentFragment children without assigning outerHTML', () => {
    interface FakeFragment {
      readonly nodeType: 11;
    }
    let parsedHtml = '';
    const replacedWith: Array<FakeFragment> = [];
    const fakeContent: FakeFragment = { nodeType: 11 };
    const slot: ReplaceableElement<FakeFragment> & { outerHTML: string } = {
      ownerDocument: {
        createElement(tagName: 'template') {
          expect(tagName).toBe('template');
          return {
            get innerHTML() {
              return parsedHtml;
            },
            set innerHTML(value: string) {
              parsedHtml = value;
            },
            content: fakeContent,
          };
        },
      },
      replaceWith(node: FakeFragment) {
        replacedWith.push(node);
      },
      get outerHTML() {
        return '<div data-gym-layout="23"></div>';
      },
      set outerHTML(_value: string) {
        throw new DOMException(
          'Cannot set outerHTML on element because its parent is not an Element',
          'NoModificationAllowedError',
        );
      },
    };

    replaceElementWithHtml(slot, '<article id="zone-23"></article>');

    expect(parsedHtml).toBe('<article id="zone-23"></article>');
    expect(replacedWith).toEqual([fakeContent]);
  });

  test('gym layout insertion uses replaceElementWithHtml and chapter hydration prepares fragments before removing skeletons', () => {
    const atlasSrc = readFileSync(resolve(webRoot, 'src/lib/guide/engine-atlas.ts'), 'utf8');
    const insertStart = atlasSrc.indexOf('function insertGymLayouts(');
    const insertEnd = atlasSrc.indexOf('function openInteriorMap(', insertStart);
    expect(insertStart).toBeGreaterThan(-1);
    expect(insertEnd).toBeGreaterThan(insertStart);
    const insertBody = atlasSrc.slice(insertStart, insertEnd);
    expect(insertBody).toContain('replaceElementWithHtml(');
    expect(insertBody).not.toContain('.outerHTML =');

    const scrollSrc = readFileSync(resolve(webRoot, 'src/lib/guide/engine-scroll.ts'), 'utf8');
    const finishStart = scrollSrc.indexOf('function _finishHydrateSection(');
    const finishEnd = scrollSrc.indexOf('sec.append(frag);', finishStart);
    expect(finishStart).toBeGreaterThan(-1);
    expect(finishEnd).toBeGreaterThan(finishStart);
    const finishBody = scrollSrc.slice(finishStart, finishEnd);
    const prehydrateIdx = finishBody.indexOf('ctx.virtualizer.prehydrateFragment(frag);');
    const skelRemoveIdx = finishBody.indexOf('skel.remove();');
    expect(prehydrateIdx).toBeGreaterThan(-1);
    expect(skelRemoveIdx).toBeGreaterThan(prehydrateIdx);
  });
});
