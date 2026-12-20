<script lang="ts">
  import type { Snippet } from 'svelte';
  import { linkVariants } from './variants';
  import type { LinkTone, LinkUnderline } from './variants';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly href: string;
    readonly external?: boolean | undefined;
    readonly tone?: LinkTone | undefined;
    readonly underline?: LinkUnderline | undefined;
    readonly ariaLabel?: string | undefined;
    readonly class?: string | undefined;
    readonly onclick?: ((event: MouseEvent) => void) | undefined;
    readonly children?: Snippet | undefined;
  }

  let {
    href,
    external = false,
    tone = 'default',
    underline = 'hover',
    ariaLabel,
    class: className,
    onclick,
    children,
  }: Props = $props();
</script>

<a
  {href}
  target={external ? '_blank' : undefined}
  rel={external ? 'noopener noreferrer' : undefined}
  aria-label={ariaLabel}
  data-slot="link"
  data-external={external ? 'true' : undefined}
  class={cn(linkVariants({ tone, underline }), className)}
  {onclick}
>
  {@render children?.()}
  {#if external}
    <span aria-hidden="true" class="icon-[lucide--arrow-up-right] size-3.5 shrink-0 opacity-75"></span>
  {/if}
</a>
