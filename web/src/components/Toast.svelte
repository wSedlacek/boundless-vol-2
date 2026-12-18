<script lang="ts">
  import { scrollBehavior } from '$lib/guide-motion';
  import { MediaQuery } from 'svelte/reactivity';

  import { Button } from '$lib/components/ui/button';
  import { appState } from '../lib/state.svelte';
  import { Toaster } from '$lib/components/ui/sonner';

  const desktop = new MediaQuery('(hover: hover) and (pointer: fine)');
  const top = 'calc(var(--topbar-h, 128px) + var(--toast-gap, 10px))';
</script>

<div id="atlas-tip" class="atlas-tip"></div>

<Toaster
  theme={appState.effectiveTheme}
  position={desktop.current ? 'bottom-center' : 'top-center'}
  visibleToasts={1}
  closeButton
  offset={{ top, bottom: 64 }}
  mobileOffset={{ top, bottom: 64 }}
/>
<Button
  variant="ghost"
  size="auto"
  type="button"
  id="btt-btn"
  class="btt-btn"
  onclick={() => window.scrollTo({ top: 0, behavior: scrollBehavior() })}
  aria-label="Back to top"
>
  <svg
    width="13"
    height="13"
    viewBox="0 0 16 16"
    fill="none"
    stroke="currentColor"
    stroke-width="2.4"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path d="M8 13V3M3.5 7.5L8 3l4.5 4.5" />
  </svg>
  <span>Top</span>
</Button>
