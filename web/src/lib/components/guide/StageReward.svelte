<script lang="ts">
  import { appState } from '$lib/state.svelte';
  import { machineProgressKey } from '$lib/guide/campaign-progress';
  import ProgressPill from './ProgressPill.svelte';
  import { Button } from '$lib/components/ui/button';
  let { machine, scope }: { machine: { key: string; area: string }; scope?: 'act1' | 'act3' | undefined } = $props();
  const track = $derived(machineProgressKey(machine.key, appState.edition, scope));
</script>

<div class="stage-reward flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
  <Button
    variant="outline"
    size="sm"
    class="max-w-full whitespace-normal h-auto min-h-7"
    data-item-link={machine.key}
    aria-haspopup="dialog"
  >
    {machine.key.toUpperCase()} · {machine.area}
  </Button>
  {#if track}
    <ProgressPill verb="Obtained" {track} label={'Mark ' + machine.key.toUpperCase() + ' obtained'} />
  {/if}
</div>

<style>
  .stage-reward {
    grid-column: 2;
    grid-row: 4;
    margin: 0 18px 14px;
    min-width: 0;
  }
  @media (max-width: 640px) {
    .stage-reward {
      margin: 4px 0 0;
    }
  }
</style>
