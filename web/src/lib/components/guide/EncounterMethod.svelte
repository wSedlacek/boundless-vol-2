<script lang="ts">
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import TypeIcon from '$lib/components/guide/TypeIcon.svelte';
  import { MON_IMG, BLANK_GIF } from '$lib/assets';
  import { upgradeEncounterContainerV2 } from '$lib/guide/editorial-routes';
  import { actOne } from '$lib/act-one';
  import { UNWRITTEN_STARTER_NAMES } from '$lib/act-one-index';
  import type { UnwrittenEncounterEntry } from '$lib/unwritten-walkthrough';
  let {
    id,
    entries,
    label,
    prefix = '',
    encounterId,
  }: {
    id?: string | undefined;
    entries: readonly (UnwrittenEncounterEntry & { form?: { i: number; s: string; t: readonly string[] } })[];
    label: string;
    prefix?: string;
    encounterId?: number | undefined;
  } = $props();
</script>

<div
  {id}
  class="enc-method scroll-mt-28"
  data-encounter-method
  data-trilogy-encounter={encounterId}
  {@attach upgradeEncounterContainerV2}
>
  <div class="enc-mhdr">
    <span class="enc-badge">{label}</span>
    <span class="enc-mcnt">{`${prefix}${entries.length} species`}</span>
  </div>
  <div class="enc-chips">
    {#each entries as entry (entry.form?.i ?? entry.species)}
      {@const meta = entry.form ?? actOne()?.getUnwrittenSpeciesMeta(entry.species)}
      {@const sprUrl = meta?.s ? MON_IMG[meta.s] || BLANK_GIF : BLANK_GIF}
      {@const isStarter = UNWRITTEN_STARTER_NAMES.has(entry.species)}
      <div
        class={['enc-chip clk-link', { 'is-starter-chip': isStarter }]}
        data-dex={meta?.i ?? undefined}
        role="button"
        tabindex="0"
      >
        {#if meta?.i}
          <TrackerCheckbox
            class="trk-enc-cb"
            track={`mon:${meta.i}`}
            label={`Mark ${entry.species} as caught`}
            stopPropagation
          />
        {/if}
        <img
          class="enc-spr"
          data-mon={meta?.s}
          src={sprUrl}
          width="32"
          height="32"
          loading="lazy"
          decoding="async"
          alt={entry.species}
        />
        <div class="enc-info">
          <div class="enc-row1">
            <b class="enc-sp">{entry.species}</b>
            <span class={['enc-rate', { 'enc-rate-rare': entry.rate === 5, 'enc-rate-ultra': entry.rate <= 4 }]}>
              {`${entry.rate <= 4 ? '★ ' : ''}${entry.rate}%`}
            </span>
          </div>
          <div class="enc-row2">
            <span class="enc-types">
              {#each meta?.t ?? [] as tp (`${entry.species}-${tp}`)}
                <TypeIcon name={tp} size="small" />
              {/each}
            </span>
            <span class="enc-lv">
              {`Lv ${entry.minLv}${entry.maxLv > entry.minLv ? `–${entry.maxLv}` : ''}`}
            </span>
          </div>
        </div>
      </div>
    {/each}
  </div>
</div>

<style>
  .is-starter-chip {
    box-shadow: inset 2px 0 0 #10b981;
  }
</style>
