import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { PatchManifest, RomInspectResult } from '../src/lib/patcher-types';
import {
  CASCADE_W2_SHA256,
  CASCADE_W2_SIZE,
  CLEAN_B2_SHA256,
  CLEAN_B2_SIZE,
  detectAlternateBuildOption,
  formatBuildSummaryLabel,
  pickInitialFormState,
  resolvePatcherRelease,
} from '../src/lib/patcher-form';

const BB2_PATCH_SHA256 = 'f5114662588c1c8862e413168b35009b1ee5835ee36e0a6254e30b060523d516';
const BB2_PATCH_SIZE = 76218083;
const BB2_ROM_SHA256 = 'de9de7d5d0bb6acd1e6fd7275b88ee84957cb1e9b2f87acb7f5b4c5813864949';

const manifestPath = join(import.meta.dir, '..', 'public', 'patcher', 'manifest.json');
const manifest = JSON.parse(readFileSync(manifestPath, 'utf-8')) as PatchManifest;

describe('Web patcher manifest & build form resolution', () => {
  test('defines Classic 2D and 3D Background builds for both DS ROM and New 3DS CIA without level metadata', () => {
    expect(manifest.schemaVersion).toBe(1);
    expect(Array.isArray(manifest.releases)).toBe(true);

    const classic2d = manifest.releases.filter((r) => !r.has3dBackgrounds);
    const with3d = manifest.releases.filter((r) => r.has3dBackgrounds === true);

    expect(classic2d.length).toBe(2);
    expect(with3d.length).toBe(2);

    for (const rel of manifest.releases) {
      expect('level' in rel).toBe(false);
      expect('levelLabel' in rel).toBe(false);
    }

    for (const rel of classic2d) {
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

    for (const rel of with3d) {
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

  test('resolves all 4 form combinations (format x 3D backgrounds)', () => {
    expect(resolvePatcherRelease(manifest.releases, 'nds-rom', false)?.id).toBe('boundless-b2-redux-no3d-nds');
    expect(resolvePatcherRelease(manifest.releases, 'nds-rom', true)?.id).toBe('boundless-b2-redux-3d-nds');
    expect(resolvePatcherRelease(manifest.releases, '3ds-cia', false)?.id).toBe('boundless-b2-redux-no3d-cia');
    expect(resolvePatcherRelease(manifest.releases, '3ds-cia', true)?.id).toBe('boundless-b2-redux-3d-cia');
    expect(pickInitialFormState(manifest.releases)).toEqual({
      source: 'hosted',
      platform: 'nds-rom',
      use3dBackgrounds: false,
    });
    expect(pickInitialFormState([])).toEqual({
      source: 'custom',
      platform: 'nds-rom',
      use3dBackgrounds: false,
    });
  });

  test('suggests toggling 3D backgrounds when the alternate valid base ROM is dropped', () => {
    const cw2Info: RomInspectResult = {
      fileName: 'CascadeWhite2.nds',
      fileSize: CASCADE_W2_SIZE,
      virtualSize: CASCADE_W2_SIZE,
      isTrimmed: false,
      headerTitle: 'POKEMON W2',
      gameCode: 'IRDO',
      makerCode: '01',
      rawSha256: CASCADE_W2_SHA256,
      paddedSha256: CASCADE_W2_SHA256,
    };
    const b2Info: RomInspectResult = {
      fileName: 'Black2.nds',
      fileSize: CLEAN_B2_SIZE,
      virtualSize: CLEAN_B2_SIZE,
      isTrimmed: false,
      headerTitle: 'POKEMON B2',
      gameCode: 'IREO',
      makerCode: '01',
      rawSha256: CLEAN_B2_SHA256,
      paddedSha256: CLEAN_B2_SHA256,
    };

    expect(
      detectAlternateBuildOption(cw2Info, 'mismatch', 'hosted', '3ds-cia', false, manifest.releases),
    ).toEqual({
      use3dBackgrounds: true,
      label: 'Cascade White 2 v0.1.82 ROM',
      actionLabel: 'Enable 3D Backgrounds →',
    });

    expect(
      detectAlternateBuildOption(b2Info, 'mismatch', 'hosted', 'nds-rom', true, manifest.releases),
    ).toEqual({
      use3dBackgrounds: false,
      label: 'Clean Pokémon Black 2 ROM',
      actionLabel: 'Switch to Classic 2D →',
    });

    expect(
      detectAlternateBuildOption(cw2Info, 'mismatch', 'custom', 'nds-rom', false, manifest.releases),
    ).toBeNull();
  });

  test('formats concise level-free summary labels', () => {
    expect(formatBuildSummaryLabel('hosted', 'nds-rom', false)).toBe('DS ROM · Classic 2D');
    expect(formatBuildSummaryLabel('hosted', '3ds-cia', true)).toBe('New 3DS CIA · 3D BGs');
    expect(formatBuildSummaryLabel('custom', 'nds-rom', false)).toBe('Custom local patch');
    expect(formatBuildSummaryLabel('custom', 'nds-rom', false, 'my.vcdiff.gz')).toBe('my.vcdiff.gz');
  });
});
