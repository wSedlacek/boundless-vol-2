<script lang="ts">
  import type { actOneArea } from '$lib/guide/act-one-area';
  import AreaEncounters from './AreaEncounters.svelte';
  import RouteTrainerGroup from './RouteTrainerGroup.svelte';
  import AtlasKeySection from './AtlasKeySection.svelte';

  import type { Attachment } from 'svelte/attachments';
  import type { ZoneParts } from '$lib/zone-content';
  import { attachGuideSections } from '$lib/guide/compiled-sections';
  import { appState } from '$lib/state.svelte';
  type Area = { key: string; area: ReturnType<typeof actOneArea> } | ZoneParts;
  let {
    areas,
    tab,
    location,
    reuse,
    multiple,
  }: {
    areas: readonly Area[];
    tab: 'wild' | 'trainers' | 'items';
    location: string;
    reuse: (nodes: HTMLElement | HTMLElement[] | null, name: string) => Attachment<HTMLElement>;
    multiple?: boolean;
  } = $props();
</script>

{#each areas as entry ('area' in entry ? entry.key : entry.zid)}
  {@const title = 'area' in entry ? entry.area.displayName : entry.title}
  <div class="wm-reuse">
    {#if (multiple ?? areas.length > 1) && title && title.trim().toLowerCase() !== location.trim().toLowerCase()}
      <h4 class="wm-zone-ttl mt-0 mb-2 text-xs font-black tracking-wider uppercase text-muted-foreground">{title}</h4>
    {/if}
    {#if 'area' in entry}
      {@const { key, area } = entry}
      {#if tab === 'wild' && area.methodEntries.length}
        <div class="rs-enc-wrap">
          <AreaEncounters title={area.displayName} methodEntries={area.methodEntries} />
        </div>
      {:else if tab === 'trainers' && area.trainers.length}
        <div class="rs-tr-wrap">
          <RouteTrainerGroup
            anchorId={'wm-bw1-' + key}
            trainers={area.trainers}
            trainerCode={area.trainerCode}
            title={area.displayName}
          />
        </div>
      {:else if tab === 'items' && area.rows.length}
        <div class="atlas-key">
          <AtlasKeySection kind="item" title={area.displayName} entries={area.rows} />
        </div>
      {/if}
    {:else if tab === 'items'}
      {#each [entry.items, entry.links] as rows, index (index)}
        {#if rows.length}<div class="atlas-key wm-reuse-key" {@attach reuse(rows, location)}></div>{/if}
      {/each}
    {:else}
      {#key tab}
        <div
          data-encounter-zone={entry.zid}
          {@attach reuse(tab === 'wild' ? entry.encounters : entry.trainers, location)}
          {@attach (node) => attachGuideSections(node, appState.edition === 'unwritten')}
        ></div>
      {/key}
    {/if}
  </div>
{/each}
