<script lang="ts">
  import type { Snippet } from 'svelte';
  import { cn } from '$lib/utils';
  let { children, class: className, framed = true }: { children: Snippet; class?: string; framed?: boolean } = $props();
</script>

<div
  class={cn(
    'grid gap-px bg-border',
    framed && 'overflow-hidden rounded-[8px] border border-solid border-border',
    className,
  )}
>
  {@render children()}
</div>
