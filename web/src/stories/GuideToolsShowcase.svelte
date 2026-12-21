<script lang="ts">
  import { attachTrainerFilters } from '$lib/components/guide/trainer-filters';
  import { Table } from '$lib/components/ui/table';
  import PlatformSelector from '../components/PlatformSelector.svelte';
  import MapGuideLinks from '$lib/components/guide/MapGuideLinks.svelte';
  import type { OutputPlatform } from '$lib/patcher-form';
  let selected = $state<OutputPlatform>('nds-rom');
  const links = [
    { anchor: 'nuvema', name: 'Nuvema Town', location: 'B1' },
    { anchor: 'dreamyard', name: 'Dreamyard', location: 'B1' },
  ];
  let target = $state(links[0]?.anchor);
</script>

<div class="grid min-w-0 gap-4">
  <h1>Build and navigation controls</h1>
  <h2 id="preview-platform">Platform</h2>
  <PlatformSelector
    labelledBy="preview-platform"
    outputPlatform={selected}
    setOutputPlatform={(value) => (selected = value)}
    manifestLoaded
    patching={false}
    hasNdsOption
    hasCiaOption
    volume={2}
  />
  <MapGuideLinks {links} jump={(anchor) => (target = anchor)} />
  <Table framed regionLabel="Current selections" caption="Build and navigation choices">
    <tbody>
      {#each [['Platform', selected], ['Destination', target]] as row (row[0])}
        <tr><th scope="row" class="p-2 text-left">{row[0]}</th><td class="p-2 text-right">{row[1]}</td></tr>
      {/each}
    </tbody>
  </Table>
  <section class="rs-tr-wrap">
    <h2>Trainer filters</h2>
    <div class="rs-tr-grid" {@attach attachTrainerFilters}>
      {#each [['Youngster', 'Patrat'], ['Twins', 'Purrloin'], ['Ranger', 'Swadloon'], ['Nurse', 'Audino']] as row (row[0])}
        <div class="rt-card p-3" data-fmt={row[0] === 'Twins' ? 'double' : 'single'}>{row.join(' · ')}</div>
      {/each}
    </div>
  </section>
</div>
