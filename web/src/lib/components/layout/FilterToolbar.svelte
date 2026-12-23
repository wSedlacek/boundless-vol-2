<script lang="ts">
  import type { Snippet } from 'svelte';
  import SearchField from './SearchField.svelte';
  import * as RadioGroup from '$lib/components/ui/radio-group';
  let {
    query = $bindable(),
    label,
    searchLabel,
    placeholder,
    compact = false,
    value,
    onValueChange,
    children,
    count,
  }: {
    query: string;
    label: string;
    searchLabel: string;
    placeholder: string;
    compact?: boolean;
    value: string;
    onValueChange: (val: string) => void;
    children: Snippet;
    count?: string;
  } = $props();
</script>

<div
  class="ref-toolbar ed-ref-toolbar ed-ref-toolbar-compact rounded-[8px] border border-border bg-card p-2 mb-3.5 shadow-none lg:flex-row! lg:items-center! lg:gap-2!"
>
  <div
    class={[
      'flex items-center gap-2 w-full shrink-0 min-w-0',
      compact ? 'lg:w-[220px] xl:w-[250px]' : 'lg:w-[250px] xl:w-[280px]',
    ]}
  >
    <SearchField
      class="rp-search ed-ref-search h-8 w-full! max-w-none! flex-1 min-w-0 rounded-[6px] border-border bg-background px-2.5 text-[12px] shadow-none"
      label={searchLabel}
      {placeholder}
      bind:value={query}
    />
  </div>
  <RadioGroup.Root
    aria-label={label}
    {value}
    {onValueChange}
    class={['ref-pills flex flex-wrap items-center gap-1 flex-1 min-w-0', { 'ed-venue-pills': compact }]}
  >
    {@render children()}
  </RadioGroup.Root>
  {#if count}
    <span
      class="shrink-0 font-mono text-[10px] font-bold uppercase tracking-[0.08em] text-muted-foreground tabular-nums max-[560px]:hidden lg:ml-auto"
      aria-live="polite"
    >
      {count}
    </span>
  {/if}
</div>

<style>
  .ed-ref-toolbar :global(.ed-ref-search) {
    width: 100% !important;
    max-width: none !important;
    height: 32px !important;
    min-height: 32px !important;
    border-radius: 6px !important;
    border-color: var(--border) !important;
    background: var(--background) !important;
    box-shadow: none !important;
  }

  .ed-ref-toolbar :global(.pill-toggle) {
    height: 30px !important;
    padding: 0 10px !important;
    border-radius: 6px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--muted-foreground) !important;
    font-size: 11.5px !important;
    font-weight: 500 !important;
    box-shadow: none !important;
  }

  .ed-ref-toolbar :global(.pill-toggle:hover) {
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
  }

  .ed-ref-toolbar :global(.pill-toggle.active) {
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
    border-color: var(--primary) !important;
    box-shadow: inset 0 -2px 0 var(--primary) !important;
  }

  .ed-ref-toolbar :global(.ed-venue-pills .pill-toggle) {
    gap: 5px;
    padding-inline: 9px !important;
  }

  @media (max-width: 1080px) {
    .ed-ref-toolbar {
      padding: 8px;
      gap: 8px;
    }

    .ed-ref-toolbar :global(.ref-pills) {
      flex-wrap: nowrap !important;
      overflow-x: auto !important;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
      width: 100%;
      gap: 6px !important;
      padding-bottom: 1px;
    }

    .ed-ref-toolbar :global(.ref-pills::-webkit-scrollbar) {
      display: none;
    }

    .ed-ref-toolbar :global(.pill-toggle) {
      flex: 0 0 auto;
    }
  }

  @media (max-width: 640px) {
    .ed-ref-toolbar :global(.ed-ref-search) {
      height: 36px !important;
      min-height: 36px !important;
      font-size: 16px !important;
    }

    .ed-ref-toolbar :global(.pill-toggle) {
      height: 32px !important;
      padding: 0 11px !important;
      font-size: 12px !important;
    }
  }
</style>
