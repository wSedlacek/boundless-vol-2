<script lang="ts">
  import { cn } from '$lib/utils.js';
  import type { HTMLTextareaAttributes } from 'svelte/elements';

  let { value = $bindable(), class: className, ...props }: HTMLTextareaAttributes = $props();
</script>

<textarea
  bind:value
  data-slot="input-group-control"
  class={cn(
    'min-h-20 min-w-0 flex-1 resize-y rounded-lg border-0 bg-transparent px-3 py-2 text-base outline-none placeholder:text-muted-foreground disabled:cursor-not-allowed md:text-sm',
    className,
  )}
  {...props}></textarea>
