<script lang="ts">
  import TypeIcon from '$lib/components/guide/TypeIcon.svelte';
  import ProgressPill from '$lib/components/guide/ProgressPill.svelte';
  import StatBlock from './StatBlock.svelte';

  import { BLANK_GIF, MON_IMG } from '$lib/assets';
  import { upgradeLegendarySpreadsV2 } from '$lib/guide/editorial-legendaries';
  import { getVol3SpeciesMeta } from '$lib/vol3-walkthrough';
  import type { Vol3StaticItem } from '$lib/vol3-walkthrough';
  import { staticUnlock } from '$lib/guide/static-unlock';
  let { st, id }: { st: Vol3StaticItem; id: string } = $props();
  const meta = $derived(getVol3SpeciesMeta(st.species));
  const { species, level, location, note } = $derived(st);
  const unlock = $derived(staticUnlock(st));
</script>

{#if meta}
  <article
    {id}
    class="leg-dex-card clk-link scroll-mt-28 my-4"
    data-dex={meta.i}
    data-static-lv={level}
    data-static-zone={location}
    data-static-cat={unlock}
    data-static-story={note}
    {@attach upgradeLegendarySpreadsV2}
  >
    <span class="dex-nm">{species}</span>
    <span class="dex-desc-snip">{unlock}</span>
    <img class="dex-spr" data-mon={meta.s} src={MON_IMG[meta.s] || BLANK_GIF} alt={species} />
    <div class="dex-card-types">
      {#each meta.t as type (type)}
        <TypeIcon name={type} size="small" />
      {/each}
    </div>
    <div class="dex-abs"><b>{meta.abilities.join(' / ')}</b></div>
    <StatBlock values={meta.st} />
    <ProgressPill track={'mon:' + meta.i} label={`Mark ${species} caught`} stopClick />
  </article>
{/if}
