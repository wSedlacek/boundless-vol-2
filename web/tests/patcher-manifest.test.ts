import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { PatchManifest, PatchReleaseEntry } from '../src/lib/patcher-types';
import { CLEAN_B2_SHA256, CLEAN_B2_SIZE, pickInitialFormState, resolvePatcherRelease } from '../src/lib/patcher-form';

const manifest = JSON.parse(readFileSync(join(import.meta.dir, '../public/patcher/manifest.json'), 'utf8')) as PatchManifest;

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

  test('allows custom patches while replacement public downloads are unavailable', () => {
    expect(pickInitialFormState([])).toEqual({ source: 'custom', platform: 'nds-rom', use3dBackgrounds: false });
    expect(resolvePatcherRelease([], 'nds-rom', false)).toBeNull();
  });

  test('resolves available platforms without selecting a private build', () => {
    const fixture = { id: 'public-nds', platform: 'nds-rom', has3dBackgrounds: false, featured: true, parts: [] } as unknown as PatchReleaseEntry;
    expect(resolvePatcherRelease([fixture], 'nds-rom', false)?.id).toBe('public-nds');
    expect(resolvePatcherRelease([fixture], 'nds-rom', true)).toBeNull();
    expect(resolvePatcherRelease([fixture], '3ds-cia', false)).toBeNull();
  });
});
