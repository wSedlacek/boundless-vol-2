<script lang="ts">
  import { nativeSelectClass } from './control';
  import type { WithElementRef } from '$lib/utils.js';
  import type { HTMLSelectAttributes } from 'svelte/elements';

  type NativeSelectProps = Omit<WithElementRef<HTMLSelectAttributes, HTMLSelectElement>, 'size'> & {
    inline?: boolean;
    size?: 'sm' | 'default';
  };

  let {
    ref = $bindable(null),
    value = $bindable(),
    class: className,
    inline = false,
    size = 'default',
    children,
    ...restProps
  }: NativeSelectProps = $props();
</script>

<div
  class={inline ? 'contents' : 'group/native-select relative w-fit has-[select:disabled]:opacity-50'}
  data-slot="native-select-wrapper"
  data-size={size}
>
  <select
    bind:value
    bind:this={ref}
    data-slot="native-select"
    data-size={size}
    class={nativeSelectClass(inline, className)}
    {...restProps}
  >
    {@render children?.()}
  </select>
  {#if !inline}<span
      class="icon-[lucide--chevron-down] shrink-0 text-muted-foreground top-1/2 right-2.5 size-4 -translate-y-1/2 pointer-events-none absolute select-none"
      aria-hidden="true"
      data-slot="native-select-icon"
    ></span>{/if}
</div>
