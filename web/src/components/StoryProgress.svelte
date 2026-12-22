<script lang="ts">
  import { STORAGE_KEYS } from '../lib/storage';
  import type { StorySnapshot } from '$lib/campaign-milestones';
  import { Button } from '$lib/components/ui/button';
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import Disclosure from '$lib/components/layout/Disclosure.svelte';
  import { t } from '$lib/i18n';
  import { loadStoredList, saveStoredList } from '$lib/profile/stored-list';
  let { snapshot }: { snapshot: StorySnapshot } = $props();
  function arcLabel({ region, arc }: StorySnapshot['milestones'][number]) {
    return arc.startsWith(region + ' ') ? arc : region + ' · ' + arc;
  }
  const rows = $derived(snapshot.milestones);
  const remaining = $derived(rows.filter((m) => !m.done));
  const current = $derived(remaining[0]);
  const key = STORAGE_KEYS.storyPins;
  let pins = $state(loadStoredList(key));
  const pinned = $derived(pins.flatMap((id) => rows.filter((m) => m.id === id)));
  function toggle(id: string) {
    pins = pins.includes(id) ? pins.filter((p) => p !== id) : [...pins, id];
    saveStoredList(key, pins);
  }
</script>

{#snippet row(entry: StorySnapshot['milestones'][number])}
  {@const selected = pins.includes(entry.id)}
  {@const active = entry.id === current?.id}
  <div class={['pf-adv-row', { 'is-done': entry.done, 'is-current': active }]}>
    <span class="pf-adv-mark" aria-hidden="true">{entry.done ? '✓' : active ? '›' : '○'}</span>
    <span class="pf-adv-txt wrap-anywhere"><small>{arcLabel(entry)}</small>{entry.title}</span>
    <Button variant="outline" size="sm" data-guide-jump={entry.anchor}>Open</Button>
    <Button
      variant="ghost"
      size="icon-sm"
      aria-label={selected ? t('storyUnpin') : t('storyPin')}
      aria-pressed={selected}
      onclick={() => toggle(entry.id)}
      class={selected ? 'text-milestone-fg' : ''}
    >
      <UiIcon icon="icon-[lucide--star]" />
    </Button>
  </div>
{/snippet}

<section class="pf-wb-band pf-story-card border-b border-border">
  <div class="pf-wb-hdr">
    <h3>
      <UiIcon icon="icon-[lucide--compass]" tone="ui-ic-sky" /> Next Story Objective
      <span class="pf-pill">{rows.length - remaining.length}/{rows.length}</span>
    </h3>
    {#if !current?.id.startsWith('v3-ch-')}
      <div class="pf-row">
        <span class={['pf-pill', { 'is-ok': snapshot.schoolDone }]}>School {snapshot.schoolDone ? '✓' : '–'}</span>
        <span
          class={[
            'pf-pill',
            { 'is-ok': snapshot.shadowWins >= 3, 'is-warn': snapshot.shadowWins > 0 && snapshot.shadowWins < 3 },
          ]}
        >
          Shadow Triad {snapshot.shadowWins}/3
        </span>
        <span class={['pf-pill', { 'is-ok': snapshot.rematchDone }]}>
          Rematch {snapshot.rematchDone ? '✓' : snapshot.hallCount != null ? 'HoF ×' + snapshot.hallCount : '–'}
        </span>
      </div>
    {/if}
  </div>
  <div class="pf-wb-body">
    {#if pinned.length}<div class="pf-adv-pins">
        {#each pinned as entry (entry.id)}{@render row(entry)}{/each}
      </div>{/if}
    {#if current}
      <div class="pf-story-now flex items-center justify-between gap-3 flex-wrap">
        <div class="pf-story-copy">
          <div class="pf-story-arc font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-milestone-fg">
            {arcLabel(current)}
          </div>
          <b>{current.title}</b>
          <p>{current.guidance}</p>
        </div>
        <Button data-guide-jump={current.anchor}>Open Chapter <UiIcon icon="icon-[lucide--chevron-right]" /></Button>
      </div>
      {#if remaining.length > 1}
        <div class="pf-story-up">
          <span>Up next</span>{#each remaining.slice(1, 4) as next (next.id)}
            <Button variant="outline" size="sm" data-guide-jump={next.anchor}>{next.arc}</Button>
          {/each}
        </div>
      {/if}
    {:else}<b>All story objectives complete</b>{/if}
    <Disclosure class="pf-adv-list" title={t('storyList') + ' · ' + rows.length}>
      <div class="pf-adv-rows">
        {#each rows as entry (entry.id)}{@render row(entry)}{/each}
      </div>
    </Disclosure>
  </div>
</section>
