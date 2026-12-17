<script lang="ts">
  import { prefersReducedMotion } from 'svelte/motion';
  import { tweenProgress } from '$lib/guide-motion';
  import { Progress as ProgressPrimitive } from 'bits-ui';
  import { cn, type WithoutChildrenOrChild } from '$lib/utils.js';

  let {
    ref = $bindable(null),
    class: className,
    max = 100,
    value = null,
    ...restProps
  }: WithoutChildrenOrChild<ProgressPrimitive.RootProps> = $props();

  let indicator = $state<HTMLDivElement>();
  let displayed = 0;

  const paint = (percent: number): void => {
    displayed = percent;
    if (!indicator) {
      return;
    }
    indicator.style.transform = `translateX(${percent - 100}%)`;
  };

  $effect(() => {
    const target = Math.min(100, Math.max(0, (100 * (value ?? 0)) / Math.max(1, max ?? 100)));

    if (prefersReducedMotion.current || target === displayed || target === 0) {
      paint(target);

      return;
    }

    // Resume from the last painted frame when another progress update arrives.
    return tweenProgress(displayed, target, paint);
  });
</script>

<ProgressPrimitive.Root
  bind:ref
  data-slot="progress"
  class={cn('bg-muted h-1 rounded-full relative flex w-full items-center overflow-x-hidden', className)}
  {value}
  {max}
  {...restProps}
>
  <div
    data-slot="progress-indicator"
    bind:this={indicator}
    class="bg-primary size-full flex-1"
    style="transform: translateX(-100%)"
  ></div>
</ProgressPrimitive.Root>
