<script lang="ts">
  import type { Snippet } from 'svelte';
  import { hashForToolPage } from '$lib/page-routes';
  import type { ToolPageId } from '$lib/page-routes';
  import { appState } from '$lib/state.svelte';

  let { page, children }: { page: Exclude<ToolPageId, 'all'>; children: Snippet } = $props();

  // Keep each tool's DOM mounted (save reader / calc bindings) but only the URL
  // Route is visible, focusable, and exposed to assistive tech.
  const active = $derived(appState.view === 'profile' && appState.activeToolPage === page && appState.profileLoaded);
  const paneId = $derived(hashForToolPage(page));
</script>

<div
  class={['pf-pane mx-auto w-full max-w-[1200px]! px-4.5 pt-0.5 mb-7 max-[720px]:px-2.5 max-[720px]:mb-22', { active }]}
  data-pfpane={page}
  id={paneId}
  hidden={!active}
  inert={!active}
>
  {@render children()}
</div>
