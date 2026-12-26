<script lang="ts">
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import type { OutputPlatform } from '../lib/patcher-form';
  let {
    value,
    selected,
    disabled,
    volume,
    comingSoon = false,
  }: {
    value: OutputPlatform;
    selected: OutputPlatform;
    disabled: boolean;
    volume: 1 | 2;
    comingSoon?: boolean;
  } = $props();
  const nds = $derived(value === 'nds-rom');
</script>

<RadioGroup.Item {value} data-patch-control={value} class={['pform-choice', { active: selected === value }]} {disabled}>
  <div class="flex items-center justify-between gap-1.5 min-w-0">
    <span class="pform-ch-title">{nds ? 'DS ROM' : 'New 3DS'}</span>
    <span class={['pform-pill', nds ? 'is-nds' : 'is-cia']}>{nds ? '.NDS' : '.CIA'}</span>
  </div>
  <span class="pform-ch-desc">
    {nds ? 'melonDS, Delta, RetroArch & TWiLight Menu++' : 'Widescreen, 3D depth, speed-up & LiveSync'}
  </span>
  <ul class="pform-ch-feats">
    <li>{nds ? 'Native DS resolution & timing' : 'Installable New 3DS CIA'}</li>
    <li>Clean <code>Black 2.nds</code> + BB2 <code>.xdelta</code></li>
    <li>
      {#if comingSoon}<span class="text-warning font-semibold">Coming soon</span>{:else}Chained BB2 + Vol. {volume === 1
          ? 'I'
          : 'II'} patch{/if}
    </li>
  </ul>
</RadioGroup.Item>
