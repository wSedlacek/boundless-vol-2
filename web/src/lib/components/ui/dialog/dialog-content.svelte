<script lang="ts">
  import { Dialog as DialogPrimitive } from 'bits-ui';
  import CloseButton from '$lib/components/ui/button/close-button.svelte';
  import { cn, type WithoutChildrenOrChild } from '$lib/utils.js';
  import DialogOverlay from './dialog-overlay.svelte';
  import DialogPortal from './dialog-portal.svelte';
  import type { Snippet, ComponentProps } from 'svelte';

  let {
    ref = $bindable(null),
    class: className,
    portalProps,
    children,
    frameClass,
    showCloseButton = true,
    ...restProps
  }: WithoutChildrenOrChild<DialogPrimitive.ContentProps> & {
    portalProps?: WithoutChildrenOrChild<ComponentProps<typeof DialogPortal>>;
    children: Snippet;
    /** Custom overlay classes (search / world-map backdrops). Presence-animated by bits-ui. */
    frameClass?: string;
    showCloseButton?: boolean;
  } = $props();
</script>

<DialogPortal {...portalProps}>
  <DialogOverlay class={frameClass} />
  <DialogPrimitive.Content
    bind:ref
    data-slot="dialog-content"
    class={cn(
      // Bits UI keeps this mounted through the shared panel transition.
      'dialog-panel outline-none',
      frameClass
        ? // Custom shells (search / map) own size & placement via className.
          'fixed z-50'
        : 'bg-popover text-popover-foreground ring-foreground/10 grid max-w-[calc(100%_-_2rem)] gap-4 rounded-xl p-4 text-sm ring-1 sm:max-w-sm top-1/2 left-1/2 z-50 w-full -translate-x-1/2 -translate-y-1/2',
      className,
    )}
    {...restProps}
  >
    {@render children?.()}
    {#if showCloseButton}
      <DialogPrimitive.Close data-slot="dialog-close">
        {#snippet child({ props })}
          <CloseButton variant="ghost" class="absolute top-2 right-2" aria-label="Close" {...props} />
        {/snippet}
      </DialogPrimitive.Close>
    {/if}
  </DialogPrimitive.Content>
</DialogPortal>
