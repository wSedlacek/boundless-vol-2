<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Button } from '$lib/components/ui/button/index.js';
  import type { ButtonSize, ButtonVariant } from '$lib/components/ui/button/index.js';
  import type { CopyStatus } from './types';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly text: string;
    readonly variant?: ButtonVariant | undefined;
    readonly size?: ButtonSize | undefined;
    readonly ariaLabel?: string | undefined;
    readonly copiedLabel?: string | undefined;
    readonly resetDelayMs?: number | undefined;
    readonly disabled?: boolean | undefined;
    readonly class?: string | undefined;
    readonly onCopy?: ((status: 'success' | 'failure') => void) | undefined;
    readonly children?: Snippet | undefined;
  }

  let {
    text,
    variant = 'ghost',
    size = 'icon-sm',
    ariaLabel = 'Copy to clipboard',
    copiedLabel = 'Copied',
    resetDelayMs = 1600,
    disabled = false,
    class: className,
    onCopy,
    children,
  }: Props = $props();

  let status = $state<CopyStatus>('idle');
  let timerId: ReturnType<typeof setTimeout> | undefined;

  $effect(() => {
    return () => {
      if (timerId !== undefined) {
        clearTimeout(timerId);
        timerId = undefined;
      }
    };
  });

  const resolvedSize = $derived<ButtonSize>(children ? (size === 'icon-sm' ? 'sm' : size) : size);
  const effectiveLabel = $derived(status === 'success' ? copiedLabel : ariaLabel);

  async function handleCopy(): Promise<void> {
    if (disabled) {
      return;
    }

    if (timerId !== undefined) {
      clearTimeout(timerId);
      timerId = undefined;
    }

    try {
      await navigator.clipboard.writeText(text);
      status = 'success';
      onCopy?.('success');
    } catch {
      status = 'failure';
      onCopy?.('failure');
    }

    timerId = setTimeout(() => {
      status = 'idle';
      timerId = undefined;
    }, resetDelayMs);
  }
</script>

<Button
  type="button"
  {variant}
  size={resolvedSize}
  {disabled}
  aria-label={effectiveLabel}
  data-slot="copy-button"
  data-status={status}
  class={cn('relative gap-1.5', className)}
  onclick={() => {
    void handleCopy();
  }}
>
  {#if status === 'success'}
    <span aria-hidden="true" class="icon-[lucide--check] size-3.5 text-emerald-600 dark:text-emerald-400"></span>
  {:else if status === 'failure'}
    <span aria-hidden="true" class="icon-[lucide--x] size-3.5 text-destructive"></span>
  {:else}
    <span aria-hidden="true" class="icon-[lucide--copy] size-3.5 text-muted-foreground"></span>
  {/if}
  {#if children}
    <span>{@render children()}</span>
  {/if}
  <span class="sr-only" aria-live="polite">{status === 'success' ? copiedLabel : ''}</span>
</Button>
