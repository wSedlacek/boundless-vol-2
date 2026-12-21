<script lang="ts">
  import { TRK } from '$lib/state.svelte';
  import { onDestroy } from 'svelte';
  import { Checkbox } from '$lib/components/ui/checkbox/index.js';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly track?: string;
    readonly mapPin?: string | undefined;
    readonly variant?: 'completion' | 'filter' | undefined;
    readonly size?: 'sm' | 'md' | undefined;
    checked?: boolean | undefined;
    indeterminate?: boolean | undefined;
    readonly disabled?: boolean | undefined;
    readonly label?: string | undefined;
    readonly title?: string;
    readonly ariaLabel?: string | undefined;
    readonly id?: string | undefined;
    readonly stopPropagation?: boolean | undefined;
    readonly class?: string | undefined;
    readonly onCheckedChange?: ((checked: boolean) => void) | undefined;
  }

  let {
    track,
    mapPin,
    variant = 'completion',
    size = 'md',
    checked = $bindable(false),
    indeterminate = $bindable(false),
    disabled = false,
    label,
    title,
    ariaLabel,
    id,
    stopPropagation = false,
    class: className,
    onCheckedChange,
  }: Props = $props();

  const generatedId = $props.id();
  const controlId = $derived(id ?? generatedId);
  const resolvedAriaLabel = $derived(ariaLabel ?? label ?? 'Toggle completion');

  let justChecked = $state(false);
  let ringTimerId: ReturnType<typeof setTimeout> | undefined;

  onDestroy(() => {
    if (ringTimerId !== undefined) {
      clearTimeout(ringTimerId);
      ringTimerId = undefined;
    }
  });

  function handleCheckedChange(nextChecked: boolean): void {
    checked = nextChecked;
    if (nextChecked) {
      indeterminate = false;
      justChecked = true;
      if (ringTimerId !== undefined) {
        clearTimeout(ringTimerId);
      }
      ringTimerId = setTimeout(() => {
        justChecked = false;
        ringTimerId = undefined;
      }, 300);
    } else {
      justChecked = false;
    }
    onCheckedChange?.(nextChecked);
  }

  function handleCheckboxClick(event: MouseEvent): void {
    if (stopPropagation) {
      event.stopPropagation();
    }
  }

  const boxClass = $derived(
    cn(
      'ed-trk-cb relative shrink-0 border-[1.75px] [border-color:color-mix(in_srgb,var(--muted-foreground)_58%,transparent)] bg-transparent transition-all duration-200',
      'hover:border-success-border hover:bg-[color-mix(in_oklch,var(--success-border)_14%,transparent)]',
      'data-[state=checked]:border-[#10b981] data-[state=checked]:bg-[#10b981] data-[state=checked]:text-white',
      'data-[state=indeterminate]:border-[#10b981] data-[state=indeterminate]:bg-[#10b981]/20 data-[state=indeterminate]:text-success',
      'before:content-[""] before:absolute before:-inset-[11px]',
      variant === 'completion' ? 'rounded-[50%]!' : 'rounded-[4px]',
      size === 'sm' ? 'size-4' : 'size-4.5',
      justChecked && 'is-just-checked',
    ),
  );
</script>

{#snippet checkbox()}
  <Checkbox
    {title}
    id={controlId}
    bind:checked
    bind:indeterminate
    {disabled}
    aria-label={resolvedAriaLabel}
    data-tracker-variant={variant}
    data-tracker-size={size}
    onclick={handleCheckboxClick}
    onCheckedChange={handleCheckedChange}
    class={boxClass}
  />
{/snippet}

{#if track}
  <input
    type="checkbox"
    class={cn('trk-cb', className)}
    data-trk={track}
    data-mp={mapPin}
    checked={!!TRK[track]}
    {disabled}
    title={resolvedAriaLabel}
    aria-label={resolvedAriaLabel}
    onclick={handleCheckboxClick}
    onchange={(event) => handleCheckedChange(event.currentTarget.checked)}
  />
{:else if label}
  <label
    for={controlId}
    data-slot="tracker-checkbox-field"
    data-tracker-variant={variant}
    data-tracker-size={size}
    class={cn(
      'ed-trk-field inline-flex min-h-11 sm:min-h-8 cursor-pointer items-center gap-2 select-none text-xs font-semibold text-foreground',
      disabled && 'cursor-not-allowed opacity-50',
      className,
    )}
  >
    {@render checkbox()}
    <span class="min-w-0 leading-snug">{label}</span>
  </label>
{:else}
  <span
    data-slot="tracker-checkbox-wrap"
    data-tracker-variant={variant}
    data-tracker-size={size}
    class={cn('ed-trk-wrap inline-flex size-5 shrink-0 items-center justify-center', className)}
  >
    {@render checkbox()}
  </span>
{/if}

<style>
  @media (prefers-reduced-motion: no-preference) {
    :global(.ed-trk-cb.is-just-checked) {
      animation: edTrkSpring 240ms var(--ease-spring-check, cubic-bezier(0.22, 1.4, 0.36, 1));
    }
  }

  @keyframes edTrkSpring {
    0% {
      transform: scale(0.86);
    }
    55% {
      transform: scale(1.08);
    }
    100% {
      transform: scale(1);
    }
  }
</style>
