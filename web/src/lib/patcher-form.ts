import type { PatchReleaseEntry, RomInspectResult } from './patcher-types';

export const CLEAN_B2_SHA256 = '2e6b2415354aa41471bc7617068dce059a59931bf5c4348a264f8043f297683a';
export const CLEAN_B2_SIZE = 536870912;
export const CASCADE_W2_SHA256 = '184b2f953768806bdc2dda79dc99aae8cea059d43e270ceeea19db7c5e88e819';
export const CASCADE_W2_SIZE = 319291392;

export type BuildSource = 'hosted' | 'custom';
export type OutputPlatform = 'nds-rom' | '3ds-cia';

export interface PatcherFormState {
  source: BuildSource;
  platform: OutputPlatform;
  use3dBackgrounds: boolean;
}

export interface AlternateBuildSuggestion {
  use3dBackgrounds: boolean;
  label: string;
  actionLabel: string;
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
    return { source: 'custom', platform: 'nds-rom', use3dBackgrounds: false };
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

/**
 * Detects when the dropped ROM matches the *other* battle-background build option
 * (Cascade White 2 vs clean Black 2) so the UI can offer a 1-click toggle.
 */
export function detectAlternateBuildOption(
  romInfo: RomInspectResult | null,
  romMatchState: 'none' | 'checking' | 'exact' | 'trimmed-ok' | 'mismatch',
  source: BuildSource,
  platform: OutputPlatform,
  use3dBackgrounds: boolean,
  releases: readonly PatchReleaseEntry[] | null | undefined,
): AlternateBuildSuggestion | null {
  if (!romInfo || romMatchState !== 'mismatch' || source === 'custom') return null;

  const isB2 =
    romInfo.rawSha256 === CLEAN_B2_SHA256 ||
    (romInfo.isTrimmed &&
      romInfo.virtualSize === CLEAN_B2_SIZE &&
      romInfo.paddedSha256 === CLEAN_B2_SHA256);
  const isCw2 = romInfo.rawSha256 === CASCADE_W2_SHA256;

  if (isCw2 && !use3dBackgrounds && resolvePatcherRelease(releases, platform, true)) {
    return {
      use3dBackgrounds: true,
      label: 'Cascade White 2 v0.1.82 ROM',
      actionLabel: 'Enable 3D Backgrounds →',
    };
  }
  if (isB2 && use3dBackgrounds && resolvePatcherRelease(releases, platform, false)) {
    return {
      use3dBackgrounds: false,
      label: 'Clean Pokémon Black 2 ROM',
      actionLabel: 'Switch to Classic 2D →',
    };
  }
  return null;
}

export function formatBuildSummaryLabel(
  source: BuildSource,
  platform: OutputPlatform,
  use3dBackgrounds: boolean,
  localPatchName?: string | null,
): string {
  if (source === 'custom') {
    return localPatchName || 'Custom local patch';
  }
  const fmt = platform === '3ds-cia' ? 'New 3DS CIA' : 'DS ROM';
  const bg = use3dBackgrounds ? '3D BGs' : 'Classic 2D';
  return `${fmt} · ${bg}`;
}
