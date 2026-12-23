<script lang="ts">
  import UiIcon from '../layout/UiIcon.svelte';
  import AtlasKeyRow from './AtlasKeyRow.svelte';
  import { ATLAS_SECTIONS } from '$lib/guide/atlas-key';
  import type { AtlasKeyEntry, AtlasSectionKind } from '$lib/guide/atlas-key';
  let {
    kind,
    title = ATLAS_SECTIONS[kind].title,
    entries,
    hovered = $bindable(null),
  }: {
    kind: AtlasSectionKind;
    title?: string;
    entries: AtlasKeyEntry[];
    hovered?: string | null;
  } = $props();
  const { icon, tone } = $derived(ATLAS_SECTIONS[kind]);
</script>

<div class="ak-sec v2-key-sec">
  <div class="ak-hdr v2-band-hdr v2-mono">
    {#if icon}
      <svg class={['ui-ic', tone]} aria-hidden="true"><use href={'#' + icon} /></svg>
    {:else}
      <UiIcon icon="icon-[lucide--arrow-right-left]" class="size-3" />
    {/if}
    <span>{title} ({entries.length})</span>
  </div>
  <div class="ak-rows">
    {#each entries as entry, index (entry.key + ':' + index)}
      <AtlasKeyRow {entry} bind:hovered />
    {/each}
  </div>
</div>
