<script lang="ts">
  import { t } from '$lib/i18n';
  import { Button } from '$lib/components/ui/button';
  import { switchEstimate } from '$lib/profile-controls.svelte';

  const next = $derived(switchEstimate.rows.find((row) => !row.fainted && !row.active));
</script>

<div class="calc-ai-drawer" id="calc-ai-drawer" hidden={!switchEstimate.open}>
  <div id="calc-ai-panel">
    {#if switchEstimate.rows.length}
      <div class="calc-ai-hdr">
        <span>
          <b>{switchEstimate.label}</b> · {switchEstimate.remaining}
          {t('calc.switchRanking')}
        </span>
        <Button variant="outline" size="sm" class="calc-ai-btn" onclick={() => switchEstimate.reset()}>
          {t('calc.resetKOs')}
        </Button>
      </div>
      <div class="calc-ai-list">
        {#each switchEstimate.rows as row, index (row.slotIndex)}
          {@const isNext = next === row}
          {@const badge = row.fainted
            ? t('calc.ko')
            : row.active
              ? t('calc.active')
              : isNext
                ? t('calc.next')
                : '#' + (index + 1)}
          <div
            class={['calc-ai-row', { 'is-next': isNext, 'is-active': row.active, 'is-fainted': row.fainted }]}
            data-slot-index={row.slotIndex}
          >
            {#if row.sprite}<img src={row.sprite} alt="" width="34" height="34" />{/if}
            <div class="calc-ai-info flex-1 min-w-0">
              <div class="calc-ai-nm">
                <b>{row.name}</b>
                <span class="calc-ai-lv">Lv {row.level}</span>
                <span
                  class={[
                    'calc-ai-badge',
                    { 'is-next': isNext, 'is-active': row.active && !row.fainted, 'is-ko': row.fainted },
                  ]}
                >
                  {badge}
                </span>
              </div>
              <div class="calc-ai-sub">
                {t('calc.ai')} <b>{row.rankScore}</b> · <b>{row.bestMoveName}</b> ({row.bestMoveEff}× · {row.loPct}–{row.hiPct}%
                · {row.koVerdict}) ·
                {row.speedTie
                  ? t('calc.tie')
                  : (row.enemyFaster ? t('calc.faster') : t('calc.slower')) + ' (' + row.enemySpe + ')'}
              </div>
            </div>
            <div class="flex shrink-0 gap-1 max-[540px]:flex-col">
              <Button
                variant="outline"
                size="sm"
                class="calc-ai-btn"
                aria-pressed={row.active}
                onclick={() => switchEstimate.target(row.slotIndex)}
              >
                {t('calc.target')}
              </Button>
              <Button
                variant="outline"
                size="sm"
                class={['calc-ai-btn', !row.fainted && 'is-ko-btn']}
                onclick={() => switchEstimate.toggleKo(row.slotIndex)}
              >
                {row.fainted ? t('calc.revive') : t('calc.ko')}
              </Button>
            </div>
          </div>
        {/each}
      </div>
    {:else}
      <div class="calc-ai-empty">
        {t('calc.emptyTeam')}
      </div>
    {/if}
  </div>
</div>
