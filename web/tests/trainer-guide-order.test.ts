import { describe, expect, test } from 'bun:test';
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  assembleSectionHtml,
  collectTrainerGuideOrder,
  overlayPackedBlocks,
  trainerGuideRankMap,
  compareTrainerGuideRanks,
} from '../src/lib/trainer-guide-order';
import { readProfileEngineSource } from './fixtures';

const webRoot = resolve(import.meta.dirname, '..');

function readJson(file: string) {
  return JSON.parse(readFileSync(resolve(webRoot, file), 'utf8'));
}

function loadGuideOrder() {
  const meta = readJson('src/generated/meta.json') as {
    data: { core: string };
    trTidToKey: Record<string, string>;
    guideSections: Array<{ id: string; chunkUrl: string; vblockCount?: number }>;
  };
  const coreName =
    readdirSync(resolve(webRoot, 'public/data')).find((name) => name.startsWith('core.') && name.endsWith('.json')) ??
    meta.data.core;
  const trainers = readJson(`public/data/${coreName.replace(/^.*\//, '')}`).trainers as Record<
    string,
    { n?: string; a?: string; ch?: string }
  >;
  const sections = meta.guideSections.map((sec) => {
    const chunk = readJson(`public/${sec.chunkUrl}`) as {
      shell?: string;
      blocks?: string[];
      packs?: Array<{ start: number; url: string }>;
    };
    const blocks = overlayPackedBlocks(
      [...(chunk.blocks || [])],
      (chunk.packs || []).map((pack) => ({
        start: pack.start,
        html: readJson(`public/${pack.url}`) as string[],
      })),
    );
    return {
      id: sec.id,
      html: assembleSectionHtml(String(chunk.shell || ''), blocks, sec.vblockCount || 0),
    };
  });
  return {
    trainers,
    order: collectTrainerGuideOrder(sections, trainers, meta.trTidToKey || {}),
  };
}

describe('trainer guide order', () => {
  test('reconstructs chapter shells around virtual blocks', () => {
    const html = assembleSectionHtml(
      'A<div class="vblock" data-vb="1"></div>B<div class="vblock enc-grid" data-vb="0"></div>C',
      ['zero', 'one'],
      2,
    );
    expect(html).toBe('AoneBzeroC');
  });

  test('Trainer Dex follows walkthrough card order, including shared variant tids', () => {
    const { trainers, order } = loadGuideOrder();
    const ranks = trainerGuideRankMap(order);
    expect(order).toHaveLength(Object.keys(trainers).length);
    expect(new Set(order).size).toBe(order.length);

    const ch1 = [161, 162, 163, 392, 164, 165, 181, 182, 180, 166, 167, 168, 169, 747, 749, 170, 748, 750];
    expect(order.slice(0, ch1.length)).toEqual(ch1);
    expect(order.indexOf(171)).toBeGreaterThan(order.indexOf(821));
    expect(order.indexOf(156)).toBeGreaterThan(order.indexOf(172));
    expect(order.indexOf(38)).toBeGreaterThan(order.indexOf(160));
    expect(order.indexOf(40)).toBeGreaterThan(order.indexOf(38));
    expect(order.indexOf(39)).toBeGreaterThan(order.indexOf(40));
    expect(compareTrainerGuideRanks(161, 38, ranks)).toBeLessThan(0);
    expect(compareTrainerGuideRanks(392, 164, ranks)).toBeLessThan(0);
  });

  test('profile trainer dex sorts by the baked walkthrough ranks', () => {
    const src = readProfileEngineSource();
    expect(src).toContain('compareTrainerGuideRanks(a.tid, b.tid, TRAINER_GUIDE_RANKS)');
    expect(src).not.toContain('b.boss - a.boss || a.done - b.done || a.tid - b.tid');
  });
});
