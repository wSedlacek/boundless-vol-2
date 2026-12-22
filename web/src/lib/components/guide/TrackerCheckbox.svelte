<script lang="ts">
  import { TRK } from '$lib/state.svelte';
  import { onDestroy } from 'svelte';
  import { Checkbox } from '$lib/components/ui/checkbox/index.js';
  import { cn } from '$lib/utils.js';

  interface Props {
    /** Progress key. Renders a native checkbox the tracker engine keeps in sync. */
    readonly track?: string;
    readonly mapPin?: string | undefined;
    checked?: boolean | undefined;
    readonly label?: string | undefined;
    readonly title?: string;
    readonly stopPropagation?: boolean | undefined;
    readonly class?: string | undefined;
    readonly onCheckedChange?: ((checked: boolean) => void) | undefined;
  }

  let {
    track,
    mapPin,
    checked = $bindable(false),
    label = 'Toggle completion',
    title,
    stopPropagation = false,
    class: className,
    onCheckedChange,
  }: Props = $props();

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
      'before:content-[""] before:absolute before:-inset-[11px]',
      'rounded-[50%]! size-4.5',
      justChecked && 'is-just-checked',
    ),
  );
</script>

{#if track}
  <input
    type="checkbox"
    class={cn('trk-cb', className)}
    data-trk={track}
    data-mp={mapPin}
    checked={!!TRK[track]}
    title={label}
    aria-label={label}
    onclick={handleCheckboxClick}
    onchange={(event) => handleCheckedChange(event.currentTarget.checked)}
  />
{:else}
  <span
    data-slot="tracker-checkbox-wrap"
    class={cn('ed-trk-wrap inline-flex size-5 shrink-0 items-center justify-center', className)}
  >
    <Checkbox
      {title}
      bind:checked
      aria-label={label}
      data-tracker
      onclick={handleCheckboxClick}
      onCheckedChange={handleCheckedChange}
      class={boxClass}
    />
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
