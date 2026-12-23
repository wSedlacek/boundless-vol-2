<script lang="ts">
  import { scrollBehavior } from '$lib/guide-motion';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  import { Button } from '$lib/components/ui/button';
  import { appState } from '../lib/state.svelte';
  import { Toaster } from '$lib/components/ui/sonner';

  const desktop = new MediaQuery('(hover: hover) and (pointer: fine)');
  const top = 'calc(var(--topbar-h, 128px) + var(--toast-gap, 10px))';

  /** Keep the toast host inside the topmost open <dialog> so showModal() inertness never blocks toast close clicks. */
  const toastTopLayer: Attachment<HTMLDivElement> = (host) => {
    const homeParent = host.parentElement;
    const anchor = document.createComment('toast-top-layer-home');
    homeParent?.insertBefore(anchor, host);

    const syncHost = () => {
      const openDialogs = [...document.querySelectorAll<HTMLDialogElement>('dialog[open]')];
      const activeDialog = openDialogs.at(-1) ?? null;
      if (activeDialog) {
        if (host.parentElement !== activeDialog) {
          activeDialog.append(host);
        }
      } else if (homeParent && host.parentElement !== homeParent) {
        homeParent.insertBefore(host, anchor.nextSibling);
      }
    };

    const events = new AbortController();
    document.addEventListener('guide:dialog-open', syncHost, { signal: events.signal });
    // "close" does not bubble.
    document.addEventListener('close', syncHost, { capture: true, signal: events.signal });
    syncHost();

    return () => {
      events.abort();
      if (homeParent && host.parentElement !== homeParent) {
        homeParent.insertBefore(host, anchor.nextSibling);
      }
      anchor.remove();
    };
  };
</script>

<div id="atlas-tip" class="atlas-tip"></div>

<div class="toast-top-layer" {@attach toastTopLayer}>
  <Toaster
    theme={appState.effectiveTheme}
    position={desktop.current ? 'bottom-center' : 'top-center'}
    visibleToasts={1}
    closeButton
    offset={{ top, bottom: 64 }}
    mobileOffset={{ top, bottom: 64 }}
  />
</div>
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

<style>
  .toast-top-layer {
    position: fixed;
    inset: 0;
    z-index: var(--z-index-toast);
    width: 100vw;
    height: 100vh;
    max-width: none;
    max-height: none;
    margin: 0;
    padding: 0;
    border: 0;
    background: transparent;
    overflow: visible;
    pointer-events: none;
  }

  .toast-top-layer :global([data-sonner-toaster]) {
    pointer-events: auto;
  }
</style>
