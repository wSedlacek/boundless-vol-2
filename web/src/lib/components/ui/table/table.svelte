<script lang="ts">
  import { cn, type WithElementRef } from '$lib/utils.js';
  import type { HTMLTableAttributes } from 'svelte/elements';

  let {
    ref = $bindable(null),
    class: className,
    children,
    regionLabel,
    caption,
    framed = false,
    ...restProps
  }: WithElementRef<HTMLTableAttributes> & { regionLabel?: string; caption?: string; framed?: boolean } = $props();
  function trackTable(node: HTMLTableElement) {
    ref = node;
    return () => {
      ref = null;
    };
  }
</script>

<div
  data-slot="table-container"
  role={regionLabel ? 'region' : undefined}
  aria-label={regionLabel}
  class={[
    'relative w-full min-w-0 overflow-x-auto',
    framed && 'rounded-[8px] border border-solid border-border bg-card shadow-none',
  ]}
>
  <table {@attach trackTable} data-slot="table" class={cn('w-full caption-bottom text-sm', className)} {...restProps}>
    {#if caption}<caption class="sr-only">{caption}</caption>{/if}
    {@render children?.()}
  </table>
</div>
