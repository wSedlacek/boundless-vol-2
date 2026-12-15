<script lang="ts">
  import '../styles/09-profile.css';
  import { onMount, tick } from 'svelte';
  import { META } from '../lib/assets';
  import {
    ensureCoreLoaded,
    ensureDexLoaded,
    ensurePfDataLoaded,
    ensureTrMonsLoaded,
    fetchChunk,
  } from '../lib/data';
  import { initProfileEngine } from '../generated/profile-engine.js';
  import { appState } from '../lib/state.svelte';

  let { onReady }: { onReady?: () => void } = $props();
  let html = $state('');
  let ready = $state(false);

  onMount(async () => {
    try {
      const [profileHtml] = await Promise.all([
        fetchChunk(META.chunks.viewProfile),
        ensureCoreLoaded(),
        ensureDexLoaded(),
        ensureTrMonsLoaded(),
        ensurePfDataLoaded(),
      ]);
      html = profileHtml;
      await tick();
      const w = window as any;
      const deps = typeof w.__bb2GetProfileDeps === 'function' ? w.__bb2GetProfileDeps() : null;
      if (deps) {
        initProfileEngine(deps);
      }
      ready = true;
      appState.profileLoaded = true;
      onReady?.();
    } catch (err) {
      console.error('Failed to load Trainer Profile suite:', err);
    }
  });
</script>

{#if html}
  {@html html}
{:else}
  <div class="sec-chunk-loading">Loading Trainer Profile, Save Parser &amp; LiveSync Suite…</div>
{/if}
