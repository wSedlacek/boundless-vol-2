<script lang="ts">
  import type { Snippet } from 'svelte';
  import SearchField from '$lib/components/layout/SearchField.svelte';
  import ProgressSummary from './ProgressSummary.svelte';
  let {
    summaryId,
    metrics,
    percent,
    inputId,
    label,
    query = $bindable(''),
    filters,
    children,
  }: {
    summaryId: string;
    metrics: [string, number, number][];
    percent: number;
    inputId: string;
    label: string;
    query: string;
    filters: Snippet;
    children: Snippet;
  } = $props();
</script>

<div class="pf-trdex-card pf-trdex-workbench rounded-[8px] border border-border bg-card overflow-hidden">
  <ProgressSummary id={summaryId} {metrics} {percent} />
  <div
    class="pf-trdex-toolbar grid grid-cols-1 md:grid-cols-[minmax(0,1fr)_auto] md:items-center gap-2 px-3 py-2.5 sm:px-4 border-b border-border bg-card"
  >
    <SearchField
      insetClass="pf-search-wrap w-full"
      class="pf-input pl-9!"
      id={inputId}
      {label}
      placeholder={label + '…'}
      bind:value={query}
    />
    <div class="pf-chip-toggles pf-trdex-filters flex items-center gap-2 w-full md:w-auto min-w-0">
      {@render filters()}
    </div>
  </div>
  {@render children()}
</div>
