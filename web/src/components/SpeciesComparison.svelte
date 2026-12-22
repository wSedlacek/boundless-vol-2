<script lang="ts">
  import { comparisonState } from '$lib/profile-controls.svelte';
  import { BLANK_GIF, MON_IMG, TYPES } from '$lib/assets';
  import { TYPE_CHART } from '$lib/damage-calc';
  import { STAT_LABELS } from '$lib/components/guide/stats';
  import SpeciesCard from '$lib/components/guide/SpeciesCard.svelte';
  import TypeIcon from '$lib/components/guide/TypeIcon.svelte';
  const picks = $derived(comparisonState.picks);
  const best = $derived(Array.from({ length: 7 }, (_, i) => Math.max(...picks.map((p) => p.st?.[i] ?? 0))));
  function matchups(types: readonly number[]) {
    const multipliers = TYPE_CHART.map((row) => types.reduce((m, i) => m * (row[i] ?? 1), 1));
    return {
      weak: multipliers.flatMap((m, i) => (m >= 2 ? [i] : [])),
      resisted: multipliers.filter((m) => m <= 0.5).length,
    };
  }
</script>

<div class="pf-cmp-sels grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-2 mb-2.5">
  {#each ['Slot 1 Pokémon…', 'Slot 2 Pokémon…', 'Slot 3 Pokémon (optional)…'] as label, i (label)}
    <div class="pf-combo" id={'cmp-combo-' + i} data-placeholder={label}></div>
  {/each}
</div>
<div class="pf-cmp-grid" id="pf-cmp-grid">
  {#each picks as p, index (index)}
    {@const matchup = matchups(p.t)}
    <SpeciesCard {p} bestTotal={picks.length > 1 && best[6] === p.st?.[6]} sprUrl={MON_IMG[p.s] || BLANK_GIF}>
      {#snippet summary()}<div class="pf-cmp-bst">
          {matchup.weak.length} Weak · {matchup.resisted} Res/Imm
        </div>{/snippet}
      {#snippet comparison()}
        <div class="pf-cmp-bars flex flex-col gap-1 px-3 py-2">
          {#each STAT_LABELS as name, i (name)}
            {@const value = p.st?.[i] ?? 0}
            <div class={['pf-cmp-srow', { 'is-win': picks.length > 1 && value === best[i] }]}>
              <span class="pf-cmp-slbl font-extrabold text-slate-500">{name}</span>
              <b class="pf-cmp-sval">{value}</b>
              <span class="pf-cmp-sbar h-[5px] rounded-full overflow-hidden">
                <i style:width={Math.min(100, value / 2) + '%'}></i>
              </span>
            </div>
          {/each}
        </div>
        <div class="pf-cmp-weak-row flex items-center gap-1.5 px-3 pb-2">
          <span class="pf-cmp-wlbl">Weak:</span>
          <div class="pf-cmp-wchips flex flex-wrap gap-[3px]">
            {#each matchup.weak as ti (ti)}<TypeIcon name={TYPES[ti]} />{:else}<span class="pf-muted">None</span>{/each}
          </div>
        </div>
      {/snippet}
    </SpeciesCard>
  {:else}<div class="pf-empty col-span-full!">
      Pick up to 3 Pokémon above to compare base stats, abilities, and type matchups side-by-side.
    </div>{/each}
</div>
