<script lang="ts">
  import { releaseRosters } from '$lib/guide/editorial-bosses';
  import { untrack } from 'svelte';
  import { ensureCoreLoaded } from '$lib/data';
  import { linkifyRewardItemsInDom } from '$lib/guide/editorial';
  import { syncRivalStarterV2 } from '$lib/guide/editorial-rivals';
  import { NUVEMA_STARTER, nuvemaStarter, rivalBranches, starterRosterIndex } from '$lib/vol3-starters';
  import SegmentedControl from '$lib/components/layout/SegmentedControl.svelte';
  import { appState } from '$lib/state.svelte';
  import { mountBattle, rosterLabel } from '$lib/vol3-battles';
  import { cleanVol3DisplayName } from '$lib/vol3-walkthrough';
  import type { Vol3ExtraBoss, Vol3GymBoss } from '$lib/vol3-walkthrough';

  let { boss, anchorId }: { boss: Vol3GymBoss | Vol3ExtraBoss; anchorId: string } = $props();
  const starter = $derived(nuvemaStarter(appState.giftChoices));
  const variants = $derived(rivalBranches(boss));
  let selected = $derived(boss.id === 'bw1_gym1_striaton' ? starterRosterIndex(boss, starter) : 0);

  function attachBattle(host: HTMLElement) {
    const card = mountBattle(
      host,
      boss,
      selected,
      appState.diff,
      untrack(() => starter),
      variants,
    );
    if (variants && card) {
      $effect(() => {
        if (starter !== card.dataset['v2Starter']) {
          syncRivalStarterV2(card, starter, NUVEMA_STARTER);
        }
      });
    }
    void ensureCoreLoaded().then(() => linkifyRewardItemsInDom(host));
    return () => releaseRosters(host);
  }
</script>

<div id={anchorId} class="scroll-mt-24">
  {#if !variants && boss.rosters.length > 1}
    <SegmentedControl
      label={cleanVol3DisplayName(boss.name)}
      options={boss.rosters.map((roster) => rosterLabel(roster.trainerName))}
      bind:selected
    />
  {/if}
  <div {@attach attachBattle}></div>
</div>
