<script lang="ts">
  import { appState, hideGuideToast } from '../lib/state.svelte';
</script>

<div id="atlas-tip" class="atlas-tip"></div>

<!-- svelte-ignore a11y_click_events_have_key_events a11y_no_noninteractive_element_interactions -->
<div
  id="guide-toast"
  class="guide-toast{appState.toastKind ? ' is-' + appState.toastKind : ''}{appState.toastOpen ? ' show' : ''}"
  role="status"
  aria-live="polite"
  onclick={hideGuideToast}
>
  {appState.toastMsg}
</div>

<button
  type="button"
  id="btt-btn"
  class="btt-btn"
  onclick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
  aria-label="Back to top"
>
  <svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 13V3M3.5 7.5L8 3l4.5 4.5"/></svg>
  <span>Top</span>
</button>
