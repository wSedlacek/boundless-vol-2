<script lang="ts">
  import type { HTMLInputAttributes } from 'svelte/elements';
  import { Input } from '$lib/components/ui/input';
  import * as InputGroup from '$lib/components/ui/input-group';
  import UiIcon from './UiIcon.svelte';

  let {
    label,
    placeholder = label,
    value = $bindable(),
    grouped = false,
    insetClass,
    class:
      className = 'w-full sm:w-64 rounded-lg border border-border bg-card px-3 py-1.5 text-[13px] text-foreground placeholder:text-muted-foreground',
    ...attrs
  }: Pick<HTMLInputAttributes, 'id' | 'class' | 'placeholder' | 'oninput' | 'onkeydown' | 'disabled'> & {
    label: string;
    value?: string;
    grouped?: boolean;
    insetClass?: string;
  } = $props();
  const Control = $derived(grouped || insetClass !== undefined ? InputGroup.Input : Input);
</script>

{#snippet field()}
  <Control {...attrs} type="search" bind:value {placeholder} aria-label={label} class={className} />
{/snippet}
{#if insetClass !== undefined}
  <InputGroup.Root inset class={insetClass}>
    <UiIcon icon="icon-[lucide--search]" tone="pf-search-ic" />
    {@render field()}
  </InputGroup.Root>
{:else}
  {@render field()}
{/if}
