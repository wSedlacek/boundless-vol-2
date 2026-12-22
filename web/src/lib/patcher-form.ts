import type { PatchCompanionSpec, PatchReleaseEntry } from './patcher-types';

export const CLEAN_B2_SHA256 = '2e6b2415354aa41471bc7617068dce059a59931bf5c4348a264f8043f297683a';
export const CLEAN_B2_SIZE = 536_870_912;

export const DEFAULT_BB2_COMPANION_SPEC: PatchCompanionSpec = {
  mode: 'chain',
  id: 'boundless-black-2-v1.1.0',
  title: 'Boundless Black 2 v1.1.0 Patch',
  filename: 'boundless-black-2-v1.1.0.xdelta',
  size: 76_218_083,
  sha256: 'f5114662588c1c8862e413168b35009b1ee5835ee36e0a6254e30b060523d516',
  stage1OutputSize: 536_870_912,
  stage1OutputSha256: 'de9de7d5d0bb6acd1e6fd7275b88ee84957cb1e9b2f87acb7f5b4c5813864949',
  stage1OutputLabel: 'Boundless Black 2 v1.1.0',
  downloadUrl: 'https://magickappy.github.io/boundless-black-2/download/',
  downloadLabel: 'Boundless Black 2 Download',
  description:
    'Stage 1 applies your boundless-black-2-v1.1.0.xdelta onto clean Black 2 locally, then Stage 2 layers our Vol. I + Vol. II delta on top  -  zero Boundless Black 2 v1.1.0 assets redistributed.',
};

/**
 * Returns the companion patch spec for the active release, falling back to the
 * canonical Boundless Black 2 v1.1.0 delta when no hosted release manifest is loaded yet.
 */
export function resolveCompanionSpec(selectedRelease: PatchReleaseEntry | null | undefined): PatchCompanionSpec | null {
  if (selectedRelease) {
    return selectedRelease.companionPatch ?? null;
  }

  return DEFAULT_BB2_COMPANION_SPEC;
}

export type BuildSource = 'hosted' | 'custom';

export type OutputPlatform = 'nds-rom' | '3ds-cia';

export interface PatcherFormState {
  source: BuildSource;
  platform: OutputPlatform;
  volume: 1 | 2;
}

/**
 * Finds the manifest release matching the chosen output format and volume.
 */
export function resolvePatcherRelease(
  releases: ReadonlyArray<PatchReleaseEntry> | null | undefined,
  platform: OutputPlatform,
  volume: 1 | 2,
): PatchReleaseEntry | null {
  return releases?.find((r) => r.platform === platform && r.volume === volume && r.has3dBackgrounds) ?? null;
}

/**
 * Picks sensible initial form options from the loaded release manifest.
 */
export function pickInitialFormState(releases: ReadonlyArray<PatchReleaseEntry> | null | undefined): PatcherFormState {
  const available = releases?.filter((r) => r.volume === 1 || r.volume === 2);
  if (!available?.[0]) {
    return { source: 'hosted', platform: '3ds-cia', volume: 2 };
  }

  const preferred =
    available.find((r) => r.platform === '3ds-cia' && r.volume === 2 && r.parts.length > 0) ||
    available.find((r) => r.featured && r.parts.length > 0) ||
    available.find((r) => r.parts.length > 0) ||
    available.find((r) => r.featured) ||
    available[0];

  return {
    source: 'hosted',
    platform: preferred.platform,
    volume: preferred.volume ?? 2,
  };
}
