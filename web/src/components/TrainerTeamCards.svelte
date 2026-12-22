<script lang="ts">
  import TeamMemberCard from '$lib/components/guide/TeamMemberCard.svelte';
  import { Effect } from 'effect';
  import { getTrainers, loadCore, loadDexIndex, loadTrMons } from '$lib/data';
  import { loadSpritePack } from '$lib/assets';
  import { trainerParty } from '$lib/guide/engine-renderers';
  import { parallel } from '$lib/tasks';
  import EffectTask from './EffectTask.svelte';

  let { trainerId, mode }: { trainerId: number; mode: 'normal' | 'challenge' | 'easy' } = $props();

  let ready = $state(false);
  const prepare = Effect.gen(function* () {
    yield* Effect.all(
      [Effect.ignore(loadCore), Effect.ignore(loadDexIndex), Effect.ignore(loadTrMons), Effect.ignore(loadSpritePack)],
      parallel,
    );
    ready = true;
  });

  const teamData = $derived.by(() => {
    if (!ready) {
      return null;
    }
    const tr = getTrainers()[trainerId];
    if (!tr) {
      return null;
    }
    return trainerParty(tr, mode);
  });
</script>

<EffectTask task={prepare} />
<div class="v2-team-stack" aria-busy={!ready}>
  {#if teamData?.length}
    {#each teamData as { k, tm, p }, idx (k)}
      {#if p}
        <TeamMemberCard
          species={p}
          build={{
            level: tm.lv,
            ability: tm.ab,
            item: tm.it,
            moves: tm.mvs,
            stats: tm.st,
            up: tm.pi,
            down: tm.mi,
            shiny: Boolean(tm.sh),
          }}
          partyKey={k}
          {mode}
          lead={idx === 0 && teamData.length > 1}
          ace={teamData.length > 1 && idx === teamData.length - 1}
        />
      {/if}
    {/each}
  {:else}
    <p class="bg-card p-3 text-sm text-muted-foreground">
      {ready ? 'Team unavailable. Open the trainer for details.' : 'Loading team…'}
    </p>
  {/if}
</div>

<style>
  .v2-team-stack {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 1px;
    background: var(--border);
  }
</style>
