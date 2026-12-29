import { describe, expect, test } from 'bun:test';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { PatchManifest, PatchReleaseEntry } from '../src/lib/patcher-types';
import {
  CLEAN_B2_SHA256,
  CLEAN_B2_SIZE,
  DEFAULT_BB2_COMPANION_SPEC,
  pickInitialFormState,
  resolveCompanionSpec,
  resolvePatcherRelease,
} from '../src/lib/patcher-form';

const file = join(import.meta.dirname, '../public/patcher/manifest.json');
const manifest: PatchManifest = existsSync(file)
  ? JSON.parse(readFileSync(file, 'utf8'))
  : {
      schemaVersion: 1,
      updatedAt: 'test',
      releases: (['nds-rom', '3ds-cia'] as const).map((platform) => ({
        id: platform,
        title: 'Test',
        subtitle: '',
        version: 'test',
        platform,
        volume: 1,
        companionPatch: DEFAULT_BB2_COMPANION_SPEC,
        outputFilename: platform === 'nds-rom' ? 'test.nds' : 'test.cia',
        outputSize: 1,
        outputSha256: '',
        expectedInputTitle: 'Test',
        expectedInputGameCode: 'IREO',
        expectedInputSize: CLEAN_B2_SIZE,
        expectedInputSha256: CLEAN_B2_SHA256,
        patchSize: 1,
        parts: [{ url: '/test', size: 1, sha256: '' }],
      })),
    };

describe('Public patcher releases', () => {
  test('requires a clean Black 2 source and Stage-1 chain', () => {
    expect(manifest.schemaVersion).toBe(1);

    for (const release of manifest.releases) {
      expect(release.volume).toBe(1);
      expect(release.expectedInputSha256).toBe(CLEAN_B2_SHA256);
      expect(release.expectedInputSize).toBe(CLEAN_B2_SIZE);
      expect(release.expectedInputGameCode).toBe('IREO');
      expect(release.companionPatch?.mode).toBe('chain');
    }
  });

  test('selects builds on both platforms', () => {
    for (const platform of ['nds-rom', '3ds-cia'] as const) {
      expect(resolvePatcherRelease(manifest.releases, platform, 1)).toMatchObject({ platform, volume: 1 });
    }
  });

  test('defaults to Vol. I CIA before and after loading the manifest', () => {
    const expected = { source: 'hosted', platform: '3ds-cia', volume: 1 } as const;
    expect(pickInitialFormState([])).toEqual(expected);
    expect(pickInitialFormState(manifest.releases)).toEqual(expected);
    const cached = manifest.releases.map((r) => ({ ...r, featured: r.platform === 'nds-rom' }));
    expect(pickInitialFormState(cached)).toEqual(expected);
    expect(resolvePatcherRelease([], '3ds-cia', 1)).toBeNull();
  });

  test('falls back to the canonical Boundless Black 2 v1.1.0 companion patch when no release is published yet', () => {
    const baseRelease: PatchReleaseEntry = {
      id: 'public-nds',
      title: 'Test',
      subtitle: 'Test',
      version: '1.0.0',
      platform: 'nds-rom',
      outputFilename: 'out.nds',
      outputSize: 0,
      outputSha256: '',
      expectedInputTitle: 'POKEMON B2',
      expectedInputGameCode: 'IREO',
      expectedInputSize: 0,
      expectedInputSha256: '',
      patchSize: 0,
      parts: [],
    };
    const fallback = resolveCompanionSpec(null);

    expect(fallback).toEqual(DEFAULT_BB2_COMPANION_SPEC);
    expect(fallback?.mode).toBe('chain');
    expect(fallback?.filename).toBe('boundless-black-2-v1.1.0.xdelta');
    expect(fallback?.size).toBe(76_218_083);
    expect(fallback?.sha256).toBe('f5114662588c1c8862e413168b35009b1ee5835ee36e0a6254e30b060523d516');

    const withCompanion: PatchReleaseEntry = {
      ...baseRelease,
      companionPatch: { ...DEFAULT_BB2_COMPANION_SPEC, filename: 'custom-bb2.xdelta' },
    };

    expect(resolveCompanionSpec(withCompanion)?.filename).toBe('custom-bb2.xdelta');

    const vanillaRelease: PatchReleaseEntry = { ...baseRelease, id: 'vanilla-b2-cia' };

    expect(resolveCompanionSpec(vanillaRelease)).toBeNull();
  });

  test('selects the requested volume and platform without falling back to another build', () => {
    for (const platform of ['nds-rom', '3ds-cia'] as const) {
      const release = resolvePatcherRelease(manifest.releases, platform, 1);
      expect(release?.outputFilename.endsWith(platform === 'nds-rom' ? '.nds' : '.cia')).toBe(true);
      if (!release) {
        throw new Error('Missing release');
      }
      expect(release.parts.length).toBeGreaterThan(0);
      expect(release.parts.reduce((total, part) => total + part.size, 0)).toBe(release.patchSize);
      expect(
        resolvePatcherRelease(
          manifest.releases.filter((r) => r !== release),
          platform,
          1,
        ),
      ).toBeNull();
    }
  });

  test('format radio cards keep stable copy across tab switches (0 CLS)', () => {
    const patcherSrc = readFileSync(join(import.meta.dirname, '../src/components/PatcherView.svelte'), 'utf8');
    expect(patcherSrc).not.toContain("outputPlatform === '3ds-cia' && !hasHostedParts");
  });
});
