import type { PatchReleaseEntry } from './patcher-types';

export const CLEAN_B2_SHA256 = '2e6b2415354aa41471bc7617068dce059a59931bf5c4348a264f8043f297683a';
export const CLEAN_B2_SIZE = 536870912;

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
  releases: readonly PatchReleaseEntry[] | null | undefined,
  platform: OutputPlatform,
  use3dBackgrounds: boolean,
): PatchReleaseEntry | null {
  if (!releases || releases.length === 0) return null;
  const exact = releases.find(
    (r) => r.platform === platform && Boolean(r.has3dBackgrounds) === use3dBackgrounds,
  );
  if (exact) return exact;
  return null;
}

/**
 * Picks sensible initial form options from the loaded release manifest.
 */
export function pickInitialFormState(
  releases: readonly PatchReleaseEntry[] | null | undefined,
): PatcherFormState {
  if (!releases || releases.length === 0) {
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
