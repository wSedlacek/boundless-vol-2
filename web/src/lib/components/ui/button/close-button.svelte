<script lang="ts">
  import Button from './button.svelte';
  import type { ButtonProps } from './variants';
  import { cn } from '$lib/utils';
  let {
    'aria-label': label,
    class: className,
    ...rest
  }: Omit<ButtonProps, 'children' | 'size' | 'href'> & { 'aria-label': string } = $props();
</script>

<Button type="button" variant="outline" size="icon-sm" aria-label={label} class={cn('shrink-0', className)} {...rest}>
  <span aria-hidden="true" class="icon-[lucide--x] size-4"></span>
</Button>
