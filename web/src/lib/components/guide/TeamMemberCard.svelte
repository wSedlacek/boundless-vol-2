<script lang="ts">
  import { BLANK_GIF, getShinyImg, MON_IMG, TYPES, TYPE_EFF } from '$lib/assets';
  import { computeMonDefense } from '$lib/trainer-dossier';
  import type { DexEntry, Difficulty } from '$lib/types';
  import type { BattleMove } from './battle-moves';
  import BattleMetadata from './BattleMetadata.svelte';
  import StatBlock from './StatBlock.svelte';
  import MoveList from './MoveList.svelte';
  import TypeIcon from './TypeIcon.svelte';
  import WeaknessList from './WeaknessList.svelte';

  interface Props {
    route?: boolean;
    wide?: boolean;
    species?: DexEntry | undefined;
    dossier?: {
      name: string;
      personalIndex: number;
      media: string;
      types: readonly string[];
      abilityKey: string;
      itemKey: string;
      weaknesses: ReturnType<typeof computeMonDefense>['weakAll'];
      typeNames: readonly string[];
      lvBase: number;
      lvTid: string;
      lvDelta: number;
    };

    build: {
      level: number;
      moves: readonly (number | BattleMove)[];
      ability?: string | undefined;
      nature?: string | null | undefined;
      item?: string | undefined;
      stats?: readonly number[] | undefined;
      /** Index of the stat the nature raises. */
      up?: number | undefined;
      /** Index of the stat the nature lowers. */
      down?: number | undefined;
      shiny?: boolean;
    };
    fallback?: number;
    lead?: boolean;
    ace?: boolean;
    partyKey?: string | undefined;
    mode?: Difficulty;
    inspect?: (index: number) => void;
  }
  let {
    route = false,
    wide = false,
    dossier,
    species,
    build,
    fallback,
    lead,
    ace,
    partyKey,
    mode,
    inspect,
  }: Props = $props();
  const { level, moves, ability, nature, item, stats, up, down, shiny } = $derived(build);
  const types = $derived(species?.t ?? []);
  const defense = $derived(computeMonDefense(types, ability, TYPES, TYPE_EFF));
  const sprite = $derived(species && ((shiny && getShinyImg(species.s)) || MON_IMG[species.s]));
  const name = $derived(dossier?.name ?? species?.n ?? '#' + fallback);
  const scaled = $derived(dossier && dossier.lvBase > 0 && dossier.lvTid ? dossier : undefined);
  const labels = $derived(dossier?.types ?? types.map((type) => TYPES[type] ?? 'Normal'));
  function markup(node: HTMLElement, html: string) {
    node.innerHTML = html;
  }
</script>

<article
  data-mon-types={route ? labels.join(' ') : undefined}
  data-trmon={dossier ? partyKey : undefined}
  class={[
    'v2-mon-cell',
    { 'is-ace': ace, 'fac-mon-card': inspect, 'v2-rt-mon-card': route, '@[680px]:col-span-2': wide },
  ]}
>
  <div class="v2-mc-grid">
    <div class="v2-mc-left">
      <button
        type="button"
        class="v2-mc-hdr is-interactive w-full border-0 bg-transparent p-0 text-left cursor-pointer"
        data-trmon={partyKey || undefined}
        data-dex={partyKey || !dossier?.personalIndex ? undefined : dossier.personalIndex}
        data-card-mode={mode}
        aria-haspopup="dialog"
        aria-label="View {name} at level {level}"
        disabled={!species && !partyKey && !dossier?.personalIndex}
        onclick={inspect && species ? () => species && inspect?.(species.i) : undefined}
      >
        {#if dossier}
          <span class="v2-mc-media relative transition-colors" {@attach (node) => markup(node, dossier?.media ?? '')}
          ></span>
        {:else}
          <span class="v2-mc-media">
            <img
              class={['px', { 'fac-mon-spr': inspect }]}
              src={sprite || BLANK_GIF}
              width="46"
              height="46"
              loading="lazy"
              alt=""
            />
          </span>
        {/if}
        <span class="v2-mc-id min-w-0">
          <span class="v2-mc-name-row flex items-center gap-1.5 min-w-0">
            <span
              class="v2-mc-name"
              data-dex={dossier?.personalIndex || undefined}
              title={dossier?.personalIndex ? 'Open ' + name + ' Pokédex entry' : undefined}
            >
              {name}
            </span>
            <span
              data-lv-b={scaled?.lvBase}
              data-lv-tid={scaled?.lvTid}
              data-lv-d={scaled?.lvDelta}
              data-lv-p={scaled ? 'Lv ' : undefined}
              class="v2-lv-tag shrink-0 font-mono text-[10px] font-semibold text-muted-foreground tabular-nums"
            >
              Lv {level}
            </span>
            {#if lead}<span class="v2-role is-lead">LEAD</span>{/if}
            {#if ace}<span class="v2-role is-ace">★ ACE</span>{/if}
          </span>
          <span class={['v2-mc-types', { 'v2-rt-types-slot': route }]}>
            {#each labels as type, i (i)}<TypeIcon name={type} />{/each}
          </span>
        </span>
      </button>

      {#if nature !== null || item}<BattleMetadata
          abilityKey={dossier?.abilityKey}
          itemKey={dossier?.itemKey}
          {ability}
          {nature}
          {item}
        />{/if}
      {#if stats && stats.length >= 6}<StatBlock
          battle
          trainerKey={dossier ? partyKey : undefined}
          values={stats}
          {up}
          {down}
        />{/if}
      {#if labels.length}<WeaknessList
          weaknesses={dossier?.weaknesses ?? defense.weakAll}
          typeNames={dossier?.typeNames}
        />{/if}
    </div>
    {#if moves.length}
      <div class="v2-mc-right-pane">
        <MoveList {moves} {types} />
      </div>
    {/if}
  </div>
</article>

<style>
  .v2-mc-hdr:focus-visible {
    outline: 2px solid var(--ring);
    outline-offset: -2px;
    border-radius: 3px;
  }
</style>
