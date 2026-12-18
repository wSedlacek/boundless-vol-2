<script lang="ts">
  import { confetti } from '@neoconfetti/svelte';
  import { prefersReducedMotion } from 'svelte/motion';
  import { onMount } from 'svelte';

  const duration = 2200;
  let burst = $state(0);

  const celebrate = (): void => {
    if (!prefersReducedMotion.current && !document.hidden) {
      burst += 1;
    }
  };

  onMount(() => {
    globalThis.addEventListener('guide:milestone', celebrate);

    return (): void => globalThis.removeEventListener('guide:milestone', celebrate);
  });

  $effect(() => {
    if (!burst) {
      return;
    }

    if (prefersReducedMotion.current) {
      burst = 0;

      return;
    }

    const timer = globalThis.setTimeout(() => {
      burst = 0;
    }, duration);

    return (): void => globalThis.clearTimeout(timer);
  });
</script>

{#if burst}
  <div class="pointer-events-none fixed inset-0 z-[100000] overflow-hidden motion-reduce:hidden" aria-hidden="true">
    {#key burst}
      <div
        class="absolute! left-1/2 top-1/3"
        use:confetti={{
          colors: ['#fbbf24', '#fde68a', '#60a5fa', '#34d399', '#f8fafc'],
          particleClass: 'guide-confetti',
          particleCount: 48,
          particleSize: 8,
          duration,
          stageWidth: Math.min(window.innerWidth * 1.2, 960),
          stageHeight: window.innerHeight * 0.75,
        }}
      ></div>
    {/key}
  </div>
{/if}
