<script lang="ts">
  import { chapterMapViewer } from '$lib/where-map';
  import { releaseRosters } from '$lib/guide/editorial-bosses';
  import { untrack } from 'svelte';
  import { ensureCoreLoaded } from '$lib/data';
  import { linkifyRewardItemsInDom } from '$lib/guide/editorial';
  import { syncRivalStarterV2 } from '$lib/guide/editorial-rivals';
  import { NUVEMA_STARTER, nuvemaStarter, rivalBranches, starterRosterIndex } from '$lib/unwritten-starters';
  import SegmentedControl from '$lib/components/layout/SegmentedControl.svelte';
  import { appState } from '$lib/state.svelte';
  import { mountBattle, rosterLabel } from '$lib/unwritten-battles';
  import { cleanUnwrittenDisplayName } from '$lib/unwritten-walkthrough';
  import type { ChapterBoss } from '$lib/unwritten-battles';
  import { whenNearby } from '$lib/guide/nearby';
  import { _syncTrkRoot } from '$lib/guide/engine-tracker';
  import { guideWindow } from '$lib/guide/guide-window';

  let { boss, anchorId }: { boss: ChapterBoss; anchorId: string } = $props();
  const lazy = $derived('data' in boss ? boss.data : undefined);
  const location = $derived('meta' in boss ? boss.meta.location : '');
  const openGym = $derived(location ? chapterMapViewer(location) : undefined);
  const starter = $derived(nuvemaStarter(appState.giftChoices));
  const variants = $derived('rosters' in boss ? rivalBranches(boss) : null);
  let selected = $derived('rosters' in boss && boss.id === 'bw1_gym1_striaton' ? starterRosterIndex(boss, starter) : 0);

  function attachBattle(host: HTMLElement) {
    const anchor = host.parentElement ?? host;
    const diff = appState.diff;
    const index = selected;
    const branches = variants;
    function render() {
      const card = mountBattle(
        host,
        boss,
        index,
        diff,
        untrack(() => starter),
        branches,
      );
      if (!card) {
        return;
      }
      if (branches) {
        $effect(() => {
          if (starter !== card.dataset['v2Starter']) {
            syncRivalStarterV2(card, starter, NUVEMA_STARTER);
          }
        });
      }
      if (lazy) {
        host.dataset['ready'] = '1';
        _syncTrkRoot(card);
        guideWindow().observeLazyImgs?.(card);
      }
      void ensureCoreLoaded().then(() => linkifyRewardItemsInDom(host));
    }
    let cancel: ReturnType<typeof whenNearby>;
    if (lazy && !host.dataset['ready']) {
      cancel = whenNearby(anchor, lazy.kind === 'gym' ? 1200 : 500, render);
    } else {
      untrack(render);
    }
    return () => {
      cancel?.();
      releaseRosters(host);
      host.replaceChildren();
    };
  }
</script>

<div
  id={anchorId}
  class={lazy ? 'my-6 scroll-mt-28' : 'scroll-mt-24'}
  data-battle-key={lazy ? `boss:v3a3_${lazy.tid}` : undefined}
>
  {#if openGym}
    <button
      type="button"
      class="atlas-var-btn mb-2 inline-flex items-center gap-2"
      aria-haspopup="dialog"
      onclick={openGym}
    >
      <span class="icon-[lucide--map] size-4" aria-hidden="true"></span>
      {location}
    </button>
  {/if}
  {#if 'rosters' in boss && !variants && boss.rosters.length > 1}
    <SegmentedControl
      label={cleanUnwrittenDisplayName(boss.name)}
      options={boss.rosters.map((roster) => rosterLabel(roster.trainerName))}
      bind:selected
    />
  {/if}
  <div {@attach attachBattle}></div>
</div>
