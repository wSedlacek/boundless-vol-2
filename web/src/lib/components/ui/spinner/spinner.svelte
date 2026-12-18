<script lang="ts">
  import { cn } from '$lib/utils.js';
  import type { HTMLAttributes } from 'svelte/elements';

  let {
    class: className,
    role = 'status',
    'aria-label': ariaLabel = 'Loading',
    ...restProps
  }: HTMLAttributes<HTMLSpanElement> = $props();
</script>

<span
  {role}
  aria-label={ariaLabel}
  class={cn('icon-[lucide--loader-circle] size-4 shrink-0 animate-spin motion-reduce:animate-none', className)}
  {...restProps}
></span>
