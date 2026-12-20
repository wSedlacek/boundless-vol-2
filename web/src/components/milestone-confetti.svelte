<script lang="ts">
  import { confetti } from '@neoconfetti/svelte';
  import { prefersReducedMotion } from 'svelte/motion';

  let { initialCount = 0 }: { initialCount?: number } = $props();

  const duration = 2200;
  let localBurst = $state(0);
  let clearedAt = $state(0);

  const totalBurst = $derived(initialCount + localBurst);
  const activeBurst = $derived(!prefersReducedMotion.current && totalBurst > clearedAt ? totalBurst : 0);

  const celebrate = (): void => {
    if (!prefersReducedMotion.current && !document.hidden) {
      localBurst += 1;
    }
  };

  $effect(() => {
    const current = activeBurst;

    if (!current) {
      return;
    }

    const timer = globalThis.setTimeout(() => {
      clearedAt = current;
    }, duration);

    return (): void => globalThis.clearTimeout(timer);
  });
</script>

<svelte:window onguide:milestone={celebrate} />

{#if activeBurst}
  <div
    class="pointer-events-none fixed inset-0 z-[100000] overflow-clip [contain:strict] motion-reduce:hidden"
    aria-hidden="true"
  >
    {#key activeBurst}
      <div
        class="absolute! left-1/2 top-1/3"
        use:confetti={{
          colors: ['#fbbf24', '#fde68a', '#60a5fa', '#34d399', '#f8fafc'],
          particleClass: 'guide-confetti',
          particleCount: 48,
          particleSize: 8,
          duration,
          stageWidth: Math.min(window.innerWidth, 960),
          stageHeight: window.innerHeight * 0.75,
        }}
      ></div>
    {/key}
  </div>
{/if}
