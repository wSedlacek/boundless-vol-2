<script lang="ts">
  import { Effect } from 'effect';
  import { loadCore, loadDexIndex, loadTrMons } from '$lib/data';
  import { loadSpritePack } from '$lib/assets';
  import { renderTrainerCards } from '$lib/guide-engine';
  import { parallel } from '$lib/tasks';
  import EffectTask from './EffectTask.svelte';

  let {
    trainerId,
    mode,
    compact = false,
  }: { trainerId: number; mode: 'normal' | 'challenge' | 'easy'; compact?: boolean } = $props();
  let ready = $state(false);
  const prepare = Effect.gen(function* () {
    yield* Effect.all(
      [Effect.ignore(loadCore), Effect.ignore(loadDexIndex), Effect.ignore(loadTrMons), Effect.ignore(loadSpritePack)],
      parallel,
    );
    ready = true;
  });
  const cards = $derived(ready ? renderTrainerCards(trainerId, mode, { compact }) : '');
</script>

<EffectTask task={prepare} />
<div class={compact ? 'compact-team' : 'trm-team'} aria-busy={!ready}>
  {#if cards}
    <!-- Only the guide renderer supplies markup. It escapes labels and uses bundled sprite URLs. -->
    {@html cards}
  {:else}
    <p class="col-span-full p-3 text-sm text-muted-foreground">
      {ready ? 'Team unavailable. Open the trainer for details.' : 'Loading team…'}
    </p>
  {/if}
</div>

<style>
  .compact-team {
    display: grid;
    gap: 8px;
    container-type: inline-size;
  }
  .compact-team :global {
    .trm-compact {
      gap: 6px;
      padding: 9px 11px;
      isolation: isolate;
    }
    .trm-compact:has(.trm-open:focus-visible) {
      outline: 2px solid var(--ring);
      outline-offset: -3px;
    }
    .trm-compact .trm-mon-ped {
      width: 46px;
      height: 46px;
    }
    .trm-compact .trm-mon-spr {
      width: 42px;
      height: 42px;
    }
    .trm-compact .trm-mon-nm {
      flex-wrap: wrap;
    }
    .trm-compact button {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      background: none;
      color: inherit;
      text-align: left;
      border: 0;
      cursor: pointer;
      padding: 0;
      font: inherit;
      min-width: 0;
      min-height: 24px;
    }
    .trm-open::after {
      content: '';
      position: absolute;
      inset: 0;
      z-index: 2;
    }
    .trm-compact button:not(.trm-open) {
      position: relative;
      z-index: 3;
    }
    .trm-compact button:not(.trm-open):hover {
      text-decoration: underline;
    }
    .trm-mon-sub,
    .trm-moves {
      display: flex;
      flex-wrap: wrap;
      gap: 2px 12px;
      font-size: 12px;
      font-weight: 600;
      line-height: 1.3;
    }
    .trm-mon-sub {
      gap: 2px 9px;
      color: var(--muted-foreground);
    }
    .trm-mon-sub button {
      overflow-wrap: anywhere;
    }
    .trm-moves {
      border-top: 1px solid var(--line);
      padding-top: 5px;
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .trm-moves i,
    .trm-mon-types i {
      width: 16px;
      height: 16px;
      flex-shrink: 0;
    }
    .trm-moves span {
      overflow-wrap: anywhere;
    }
    @container (max-width:285px) {
      .trm-moves {
        gap: 2px 6px;
        font-size: 11px;
      }
      .trm-moves i {
        width: 14px;
        height: 14px;
      }
    }
  }
</style>
