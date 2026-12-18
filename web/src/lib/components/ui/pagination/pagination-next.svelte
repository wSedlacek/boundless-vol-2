<script lang="ts">
  import { Pagination as PaginationPrimitive } from 'bits-ui';
  import { buttonVariants } from '$lib/components/ui/button/index.js';
  import { cn } from '$lib/utils.js';

  let { ref = $bindable(null), class: className, ...restProps }: PaginationPrimitive.NextButtonProps = $props();
</script>

<PaginationPrimitive.NextButton
  bind:ref
  aria-label="Go to next page"
  class={cn(buttonVariants({ variant: 'ghost', size: 'default' }), 'pr-1.5!', className)}
  {...restProps}
>
  <span class="hidden sm:block">Next</span>
  <span data-icon="inline-end" class="icon-[lucide--chevron-right] shrink-0 size-4 cn-rtl-flip" aria-hidden="true"
  ></span>
</PaginationPrimitive.NextButton>
