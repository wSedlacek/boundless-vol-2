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

/** The patcher when it loaded behind the static shell, before the app mounted. */
export let bootPatcher: Awaited<ReturnType<typeof importPatcher>>['default'] | undefined;
export async function loadBootPatcher(): Promise<void> {
  bootPatcher = (await importPatcher()).default;
}
export function importLiveSyncBar() {
  return import('../components/LiveSyncBar.svelte');
}
export async function importProfile() {
  // A synced Unwritten save names Act 1 trainers before the edition switches,
  // and a restored connection writes to the live bar as soon as the profile starts.
  const [view] = await Promise.all([import('../components/ProfileView.svelte'), loadActOne(), importLiveSyncBar()]);
  return view;
}
export function importWorldMap() {
  return import('../components/WorldMapModal.svelte');
}
export function importBugReport() {
  return import('../components/BugReport.svelte');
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
