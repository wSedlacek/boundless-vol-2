<script lang="ts">
  import type { Snippet } from 'svelte';
  import SearchField from './SearchField.svelte';
  import * as Empty from '$lib/components/ui/empty';
  import { getLang, t } from '$lib/i18n';
  let {
    query = $bindable(),
    label,
    count,
    toolbar,
    children,
  }: { query: string; label: string; count: number; toolbar: Snippet; children: Snippet } = $props();
</script>

<div class="flex flex-wrap items-center justify-between gap-3 mb-4">
  {@render toolbar()}
  <SearchField bind:value={query} {label} />
</div>
{#if count}
  {@render children()}
{:else}
  <Empty.Root role="status"><Empty.Title>{t('search.noResults', getLang())}</Empty.Title></Empty.Root>
{/if}
