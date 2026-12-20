<script lang="ts">
  import { ToggleGroup as ToggleGroupPrimitive } from 'bits-ui';
  import { setToggleGroupContext } from './context';
  import type { ToggleSize, ToggleVariant } from '$lib/components/ui/toggle/variants.js';
  import { cn } from '$lib/utils.js';

  let {
    ref = $bindable(null),
    value = $bindable(),
    class: className,
    size = 'default',
    variant = 'default',
    ...restProps
  }: ToggleGroupPrimitive.RootProps & {
    variant?: ToggleVariant;
    size?: ToggleSize;
  } = $props();

  setToggleGroupContext({
    get variant() {
      return variant;
    },
    get size() {
      return size;
    },
  });
</script>

<ToggleGroupPrimitive.Root
  bind:ref
  bind:value={value as never}
  data-slot="toggle-group"
  data-variant={variant}
  data-size={size}
  class={cn(
    'group/toggle-group inline-flex w-fit items-center rounded-lg data-[variant=outline]:border data-[variant=outline]:border-border data-[variant=outline]:bg-card',
    className,
  )}
  {...restProps}
/>
