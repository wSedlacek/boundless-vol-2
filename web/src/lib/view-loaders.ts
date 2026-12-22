import { loadActOne } from './act-one';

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
export async function importProfile() {
  // A synced Vol. III save names Act 1 trainers before the edition switches.
  const [view] = await Promise.all([import('../components/ProfileView.svelte'), loadActOne()]);
  return view;
}
export function importWorldMap() {
  return import('../components/WorldMapModal.svelte');
}
export function importFeatures() {
  return import('../components/FeaturesView.svelte');
}
export function importUniversalSearch() {
  return import('../components/UniversalSearchModal.svelte');
}
export function importMilestoneConfetti() {
  return import('../components/MilestoneConfetti.svelte');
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
