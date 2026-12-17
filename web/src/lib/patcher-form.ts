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
    'Stage 1 applies your boundless-black-2-v1.1.0.xdelta onto clean Black 2 locally, then Stage 2 layers our Enhanced + Redux delta on top  -  zero Boundless Black 2 v1.1.0 assets redistributed.',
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
  use3dBackgrounds: boolean;
}

/**
 * Finds the manifest release matching the chosen output format and 3D background option.
 */
export function resolvePatcherRelease(
  releases: ReadonlyArray<PatchReleaseEntry> | null | undefined,
  platform: OutputPlatform,
  use3dBackgrounds: boolean,
): PatchReleaseEntry | null {
  if (!releases || releases.length === 0) {
    return null;
  }

  const exact = releases.find((r) => r.platform === platform && Boolean(r.has3dBackgrounds) === use3dBackgrounds);

  if (exact) {
    return exact;
  }

  return null;
}

/**
 * Picks sensible initial form options from the loaded release manifest.
 */
export function pickInitialFormState(releases: ReadonlyArray<PatchReleaseEntry> | null | undefined): PatcherFormState {
  if (!releases?.[0]) {
    return { source: 'hosted', platform: 'nds-rom', use3dBackgrounds: false };
  }

  const preferred =
    releases.find((r) => r.featured && r.parts.length > 0) ||
    releases.find((r) => r.parts.length > 0) ||
    releases.find((r) => r.featured) ||
    releases[0];

  return {
    source: 'hosted',
    platform: preferred.platform,
    use3dBackgrounds: Boolean(preferred.has3dBackgrounds),
  };
}

export function formatBuildSummaryLabel(
  _source: BuildSource,
  platform: OutputPlatform,
  _use3dBackgrounds?: boolean,
  _localPatchName?: string | null,
): string {
  return platform === '3ds-cia' ? 'New 3DS CIA' : 'DS ROM';
}
