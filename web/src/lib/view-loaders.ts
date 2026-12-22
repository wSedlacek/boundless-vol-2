// sv-router detects lazy routes by inspecting the component function for dynamic imports.
export function importMethodology() {
  return import('../components/MethodologyView.svelte');
}
export function importCredits() {
  return import('../components/CreditsView.svelte');
}
export function importPatcher() {
  return import('../components/PatcherView.svelte');
}
export function importProfile() {
  return import('../components/ProfileView.svelte');
}
export function importWorldMap() {
  return import('../components/WorldMapModal.svelte');
}
export function importFeatures() {
  return import('../components/FeaturesView.svelte');
}
export function importCampaignDirectory() {
  return import('./components/guide/CampaignDirectory.svelte');
}
export function importUniversalSearch() {
  return import('../components/UniversalSearchModal.svelte');
}
export function importMilestoneConfetti() {
  return import('../components/milestone-confetti.svelte');
}
export function importPokedex() {
  return import('../components/PokedexView.svelte');
}

let _profileLoader: (() => Promise<void>) | null = null;

export function registerProfileLoader(fn: () => Promise<void>) {
  _profileLoader = fn;
}

export async function ensureProfileLoaded(): Promise<void> {
  if (_profileLoader) {
    await _profileLoader();
  }
}

declare module 'svelte/elements' {
  interface SvelteWindowAttributes {
    'onguide:milestone'?: (event: Event) => void;
    'onbb2:ref-subtarget'?: (event: Event) => void;
    'onbb2:profile-summary'?: (event: Event) => void;
  }
}
