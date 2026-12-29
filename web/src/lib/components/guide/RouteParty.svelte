<script lang="ts">
  import { flushSync } from 'svelte';
  import { whenNearby } from '$lib/guide/nearby';
  import { TYPES } from '$lib/assets';
  import { appState } from '$lib/state.svelte';
  import { upgradeRouteTrainerCardV2 } from '$lib/guide/editorial-routes';
  import { buildRosterFromDossierMons, rosterMembers } from '$lib/guide/editorial-bosses';
  import { getScaledMon } from '$lib/guide/trainer-scaling';
  import { actOne } from '$lib/act-one';
  import type { UnwrittenWorldTrainer } from '$lib/unwritten-walkthrough';
  import { DEX_IDX, DEX_BY_PERSONAL_INDEX, getTrainerMons } from '$lib/data';
  import BattleRoster from './BattleRoster.svelte';

  let {
    tid,
    trainer,
    keys,
    defer = false,
  }: { tid: number; defer?: boolean; trainer?: UnwrittenWorldTrainer; keys?: string[] } = $props();
  const members = $derived.by(() => {
    const diff = appState.diff;
    const mons = trainer
      ? (actOne()?.buildUnwrittenRosterMons(
          { tid: trainer.tid, trainerName: trainer.name, mons: trainer.party },
          diff,
        ) ?? [])
      : buildRosterFromDossierMons(
          (keys ?? []).map((k) => {
            const raw = getTrainerMons()[k];
            if (!raw) {
              throw new Error('Missing trainer slot ' + k);
            }
            const tm = getScaledMon(raw, diff);
            const p = DEX_BY_PERSONAL_INDEX[tm.i] ?? DEX_IDX.find((entry) => entry.i === tm.i);
            return { k, tm, p };
          }),
          { types: TYPES },
        );
    return rosterMembers(mons.map((mon) => ({ ...mon, lvTid: '', isAce: false, isLead: false })));
  });
  let visible = $state(false);

  function upgrade(node: HTMLElement) {
    const card = node.closest<HTMLElement>('.rt-card');
    if (card) {
      upgradeRouteTrainerCardV2(card);
    }
    if (!defer) {
      return;
    }
    const count = keys?.length ?? 1;
    const row = window.innerWidth < 500 ? 290 : 185;
    return whenNearby(node, count * row, () => {
      flushSync(() => {
        visible = true;
      });
    });
  }
</script>

<div class="rt-party" data-guide-party={tid} {@attach upgrade}>
  <div class="v2-tr-party-host [container-type:inline-size] w-full">
    {#if !defer || visible}<BattleRoster {members} route />{/if}
  </div>
</div>
