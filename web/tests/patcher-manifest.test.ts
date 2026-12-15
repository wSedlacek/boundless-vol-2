import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { PatchManifest } from '../src/lib/patcher-types';

const CLEAN_B2_SHA256 = '2e6b2415354aa41471bc7617068dce059a59931bf5c4348a264f8043f297683a';
const CLEAN_B2_SIZE = 536870912;
const CASCADE_W2_SHA256 = '184b2f953768806bdc2dda79dc99aae8cea059d43e270ceeea19db7c5e88e819';
const CASCADE_W2_SIZE = 319291392;
const BB2_PATCH_SHA256 = 'f5114662588c1c8862e413168b35009b1ee5835ee36e0a6254e30b060523d516';
const BB2_PATCH_SIZE = 76218083;
const BB2_ROM_SHA256 = 'de9de7d5d0bb6acd1e6fd7275b88ee84957cb1e9b2f87acb7f5b4c5813864949';

describe('Multi-level web patcher manifest', () => {
  test('defines Level 1 (chained Black 2 + BB2 patch) and Level 2 (3-way merge Cascade White 2 + BB2 patch)', () => {
    const manifestPath = join(import.meta.dir, '..', 'public', 'patcher', 'manifest.json');
    const manifest = JSON.parse(readFileSync(manifestPath, 'utf-8')) as PatchManifest;

    expect(manifest.schemaVersion).toBe(1);
    expect(Array.isArray(manifest.releases)).toBe(true);

    const level1 = manifest.releases.filter((r) => r.level === 1);
    const level2 = manifest.releases.filter((r) => r.level === 2);

    expect(level1.length).toBeGreaterThanOrEqual(1);
    expect(level2.length).toBeGreaterThanOrEqual(1);

    for (const rel of level1) {
      expect(rel.has3dBackgrounds).toBe(false);
      expect(rel.expectedInputGameCode).toBe('IREO');
      expect(rel.expectedInputSize).toBe(CLEAN_B2_SIZE);
      expect(rel.expectedInputSha256).toBe(CLEAN_B2_SHA256);
      expect(rel.companionPatch?.mode).toBe('chain');
      expect(rel.companionPatch?.filename).toBe('boundless-black-2-v1.1.0.xdelta');
      expect(rel.companionPatch?.size).toBe(BB2_PATCH_SIZE);
      expect(rel.companionPatch?.sha256).toBe(BB2_PATCH_SHA256);
      expect(rel.companionPatch?.stage1OutputSha256).toBe(BB2_ROM_SHA256);
    }

    for (const rel of level2) {
      expect(rel.has3dBackgrounds).toBe(true);
      expect(rel.expectedInputGameCode).toBe('IRDO');
      expect(rel.expectedInputSize).toBe(CASCADE_W2_SIZE);
      expect(rel.expectedInputSha256).toBe(CASCADE_W2_SHA256);
      expect(rel.inputHint?.length).toBeGreaterThan(20);
      expect(rel.companionPatch?.mode).toBe('composite');
      expect(rel.companionPatch?.filename).toBe('boundless-black-2-v1.1.0.xdelta');
      expect(rel.companionPatch?.size).toBe(BB2_PATCH_SIZE);
      expect(rel.companionPatch?.sha256).toBe(BB2_PATCH_SHA256);
    }
  });
});
