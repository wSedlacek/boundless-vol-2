<script lang="ts">
  import AtlasKeyRow from './AtlasKeyRow.svelte';
  import type { AtlasKeyEntry } from '$lib/guide/atlas-key';
  let {
    title,
    entries,
    hovered = $bindable(null),
  }: {
    title: string;
    entries: AtlasKeyEntry[];
    hovered?: string | null;
  } = $props();
</script>

<div class="ak-sec v2-key-sec">
  <div class="ak-hdr v2-band-hdr v2-mono">
    {#if entries[0]?.tone === 'building'}<svg class="ui-ic ui-ic-amber" aria-hidden="true">
        <use href="#ic-home" />
      </svg>{/if}
    <span>{title} ({entries.length})</span>
  </div>
  <div class="ak-rows">
    {#each entries as entry, index (entry.key + ':' + index)}
      <AtlasKeyRow {entry} bind:hovered />
    {/each}
  </div>
</div>
