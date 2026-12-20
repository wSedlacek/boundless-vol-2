<script lang="ts">
  import { ToggleGroup as ToggleGroupPrimitive } from 'bits-ui';
  import { getToggleGroupContext } from './context';
  import { toggleVariants, type ToggleSize, type ToggleVariant } from '$lib/components/ui/toggle/variants.js';
  import { cn } from '$lib/utils.js';

  let {
    ref = $bindable(null),
    value,
    class: className,
    size,
    variant,
    ...restProps
  }: ToggleGroupPrimitive.ItemProps & {
    variant?: ToggleVariant;
    size?: ToggleSize;
  } = $props();

  const ctx = getToggleGroupContext();
  const resolvedVariant = $derived(variant ?? ctx.variant);
  const resolvedSize = $derived(size ?? ctx.size);
</script>

<ToggleGroupPrimitive.Item
  bind:ref
  data-slot="toggle-group-item"
  data-variant={resolvedVariant}
  data-size={resolvedSize}
  class={cn(
    toggleVariants({
      variant: resolvedVariant,
      size: resolvedSize,
    }),
    'min-w-0 flex-1 shrink-0 rounded-none border-0 shadow-none first:rounded-l-lg last:rounded-r-lg focus:z-10 focus-visible:z-10 data-[variant=outline]:border-l data-[variant=outline]:border-border data-[variant=outline]:first:border-l-0',
    className,
  )}
  {value}
  {...restProps}
/>
