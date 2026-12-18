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
export function importFeatures() {
  return import('../components/FeaturesView.svelte');
}
export function importProfile() {
  return import('../components/ProfileView.svelte');
}
