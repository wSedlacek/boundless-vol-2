<script lang="ts">
  import { renderBattleStats, STAT_LABELS } from './stats';
  let {
    values,
    battle = false,
    trainerKey,
    up,
    down,
  }: {
    values: readonly number[];
    battle?: boolean;
    trainerKey?: string | undefined;
    up?: number | undefined;
    down?: number | undefined;
  } = $props();
  function statTierClass(v: number | undefined): string {
    const n = v ?? 0;
    if (n >= 120) {
      return 'dex-st-god';
    }
    if (n >= 90) {
      return 'dex-st-hi';
    }
    if (n >= 65) {
      return 'dex-st-md';
    }
    return 'dex-st-lo';
  }
</script>

{#if battle}
  <div
    class="v2-mc-stats"
    data-st-tmk={trainerKey || undefined}
    aria-label="Battle stats"
    {@attach (strip) => renderBattleStats(strip, values, up, down)}
  ></div>
{:else}
  <div class="dex-mini-stats dex-stat-ledger">
    {#each STAT_LABELS as lb, si (lb)}
      <div class="dex-ms">
        <span class="font-mono uppercase">{lb}</span>
        <b class={['font-mono tabular-nums', statTierClass(values[si])]}>{values[si]}</b>
      </div>
    {/each}
  </div>
{/if}

<style>
  .dex-stat-ledger {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 1px;
    background: var(--border);
    border: 1px solid var(--border);
    border-radius: 5px;
    overflow: hidden;
    margin-top: 6px;
  }

  .dex-stat-ledger .dex-ms {
    background: var(--surface-elevated);
    border: 0;
    border-radius: 0;
    padding: 3px 1px;
  }

  .dex-stat-ledger .dex-ms span {
    font-size: 7.5px;
    letter-spacing: 0.04em;
    color: var(--muted-foreground);
  }

  .dex-stat-ledger .dex-ms b {
    font-size: 10.5px;
    font-weight: 700;
  }

  .dex-st-lo {
    color: #be123c !important;
  }
  .dex-st-md {
    color: #b45309 !important;
  }
  .dex-st-hi {
    color: #047857 !important;
  }
  .dex-st-god {
    color: #0369a1 !important;
  }

  :global(html[data-theme='dark']) .dex-st-lo {
    color: #fb7185 !important;
  }
  :global(html[data-theme='dark']) .dex-st-md {
    color: #fbbf24 !important;
  }
  :global(html[data-theme='dark']) .dex-st-hi {
    color: #34d399 !important;
  }
  :global(html[data-theme='dark']) .dex-st-god {
    color: #38bdf8 !important;
  }
</style>
