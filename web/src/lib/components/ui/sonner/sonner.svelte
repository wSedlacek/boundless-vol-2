<script lang="ts">
  import { Toaster as Sonner, type ToasterProps as SonnerProps } from 'svelte-sonner';

  let { ...restProps }: SonnerProps = $props();
</script>

<Sonner
  class="toaster group"
  style="--normal-bg: var(--card); --normal-text: var(--ink); --normal-border: var(--line); --toast-close-button-start: unset; --toast-close-button-end: 0; --toast-close-button-transform: translate(35%, -35%);"
  toastOptions={{
    classes: {
      toast: 'rounded-xl! border-solid! text-sm! shadow-lg!',
      closeButton: 'pointer-events-auto! [&_svg]:pointer-events-none!',
    },
  }}
  {...restProps}
>
  {#snippet loadingIcon()}
    <span class="icon-[lucide--loader-circle] shrink-0 size-4 animate-spin" aria-hidden="true"></span>
  {/snippet}
  {#snippet successIcon()}
    <span class="icon-[lucide--circle-check] shrink-0 size-4" aria-hidden="true"></span>
  {/snippet}
  {#snippet errorIcon()}
    <span class="icon-[lucide--octagon-x] shrink-0 size-4" aria-hidden="true"></span>
  {/snippet}
  {#snippet infoIcon()}
    <span class="icon-[lucide--info] shrink-0 size-4" aria-hidden="true"></span>
  {/snippet}
  {#snippet warningIcon()}
    <span class="icon-[lucide--triangle-alert] shrink-0 size-4" aria-hidden="true"></span>
  {/snippet}
</Sonner>
