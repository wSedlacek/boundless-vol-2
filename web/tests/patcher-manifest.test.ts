import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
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

const manifest = JSON.parse(
  readFileSync(join(import.meta.dirname, '../public/patcher/manifest.json'), 'utf8'),
) as PatchManifest;

describe('Public patcher releases', () => {
  test('advertises only native-background builds with a clean Black 2 source', () => {
    expect(manifest.schemaVersion).toBe(1);

    for (const release of manifest.releases) {
      expect(Boolean(release.has3dBackgrounds)).toBe(false);
      expect(release.expectedInputSha256).toBe(CLEAN_B2_SHA256);
      expect(release.expectedInputSize).toBe(CLEAN_B2_SIZE);
      expect(release.expectedInputGameCode).toBe('IREO');
      expect(release.companionPatch?.mode).toBe('chain');
    }
  });

  test('defaults to hosted official builds even when the manifest is empty', () => {
    expect(pickInitialFormState([])).toEqual({ source: 'hosted', platform: 'nds-rom', use3dBackgrounds: false });
    expect(resolvePatcherRelease([], 'nds-rom', false)).toBeNull();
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

  test('resolves available platforms without selecting a private build', () => {
    const fixture: PatchReleaseEntry = {
      id: 'public-nds',
      title: 'Test',
      subtitle: 'Test',
      version: '1.0.0',
      platform: 'nds-rom',
      has3dBackgrounds: false,
      featured: true,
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

    expect(resolvePatcherRelease([fixture], 'nds-rom', false)?.id).toBe('public-nds');
    expect(resolvePatcherRelease([fixture], 'nds-rom', true)).toBeNull();
    expect(resolvePatcherRelease([fixture], '3ds-cia', false)).toBeNull();
  });

  test('format radio cards keep stable copy across tab switches (0 CLS)', () => {
    const patcherSrc = readFileSync(join(import.meta.dirname, '../src/components/PatcherView.svelte'), 'utf8');
    expect(patcherSrc).not.toContain("outputPlatform === '3ds-cia' && !hasHostedParts");
  });
});
