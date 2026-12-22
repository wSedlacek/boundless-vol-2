<script lang="ts">
  import * as Card from '$lib/components/ui/card/index.js';
  import { Badge } from '$lib/components/ui/badge/index.js';
  import TrackerCheckbox from '$lib/components/guide/TrackerCheckbox.svelte';

  interface ChecklistItem {
    readonly id: string;
    readonly label: string;
    readonly note: string;
    checked: boolean;
  }

  let demoUnchecked = $state(false);
  let demoChecked = $state(true);
  let demoIndeterminate = $state(true);
  let demoFilter = $state(true);
  let demoFilterOff = $state(false);

  let tasks = $state<Array<ChecklistItem>>([
    { id: 'badge-1', label: 'Defeat Cheren at Aspertia Gym', note: 'Basic Badge · Lv Cap 14', checked: true },
    { id: 'grotto-1', label: 'Scout Floccesy Ranch Hidden Grotto', note: 'Skill Link Minccino check', checked: false },
    { id: 'tm-workup', label: 'Collect TM83 Work Up', note: 'Post-Gym reward', checked: true },
    { id: 'rival-hugh', label: 'Clear Hugh Rival Battle #2', note: 'Virbank Complex entrance', checked: false },
  ]);

  const completedCount = $derived(tasks.filter((item) => item.checked).length);
  const allComplete = $derived(completedCount === tasks.length);
  const partiallyComplete = $derived(completedCount > 0 && completedCount < tasks.length);

  function toggleAll(next: boolean): void {
    for (const item of tasks) {
      item.checked = next;
    }
  }
</script>

<div data-no-translate class="mx-auto flex w-full max-w-4xl flex-col gap-5 text-foreground">
  <header class="flex flex-col gap-1 border-b border-border pb-3">
    <span class="text-2xs font-black tracking-widest uppercase text-primary">Tracking Control</span>
    <h1 class="m-0 text-2xl font-black tracking-tight text-foreground">TrackerCheckbox States &amp; Variants</h1>
    <p class="m-0 text-xs text-muted-foreground">
      Circular completion tracker checkboxes and rounded-square filter controls with damped CSS linear() spring motion
      and zero-CLS mobile touch padding.
    </p>
  </header>

  <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
    <Card.Root size="sm" class="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 shadow-none">
      <h2 class="m-0 text-xs font-extrabold tracking-wider uppercase text-muted-foreground">
        Completion Variant (Standard md)
      </h2>
      <div class="flex flex-col gap-2">
        <TrackerCheckbox variant="completion" size="md" bind:checked={demoUnchecked} label="Unchecked milestone" />
        <TrackerCheckbox variant="completion" size="md" bind:checked={demoChecked} label="Cleared milestone" />
        <TrackerCheckbox
          variant="completion"
          size="md"
          checked={false}
          bind:indeterminate={demoIndeterminate}
          label="Partially cleared route (indeterminate)"
        />
        <TrackerCheckbox variant="completion" size="md" checked={true} disabled={true} label="Locked completed state" />
      </div>
    </Card.Root>

    <Card.Root size="sm" class="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 shadow-none">
      <h2 class="m-0 text-xs font-extrabold tracking-wider uppercase text-muted-foreground">
        Compact Inline (sm) &amp; Filter Variant
      </h2>
      <div class="flex flex-col gap-2">
        <TrackerCheckbox variant="completion" size="sm" checked={true} label="Inline MonChip caught (size=sm)" />
        <TrackerCheckbox variant="completion" size="sm" checked={false} label="Inline MonChip uncaught (size=sm)" />
        <TrackerCheckbox variant="filter" size="md" bind:checked={demoFilter} label="Filter: Show Hidden Grotto only" />
        <TrackerCheckbox
          variant="filter"
          size="sm"
          bind:checked={demoFilterOff}
          label="Filter: Compact square toggle"
        />
      </div>
    </Card.Root>
  </div>

  <Card.Root size="sm" class="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 shadow-none">
    <div class="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-2.5">
      <TrackerCheckbox
        variant="completion"
        size="md"
        checked={allComplete}
        indeterminate={partiallyComplete}
        label="Chapter 1 Interactive Checklist (click any row to test spring)"
        onCheckedChange={toggleAll}
      />
      <Badge
        variant="outline"
        class="rounded-full border-success-border bg-success-bg px-2.5 text-2xs font-extrabold text-success"
      >
        {completedCount} / {tasks.length} Cleared
      </Badge>
    </div>

    <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
      {#each tasks as task (task.id)}
        <div
          class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border bg-surface-elevated px-3 py-2"
        >
          <TrackerCheckbox
            variant="completion"
            size="sm"
            checked={task.checked}
            label={task.label}
            onCheckedChange={(next) => {
              task.checked = next;
            }}
          />
          <span class="min-w-0 text-2xs font-semibold text-muted-foreground">{task.note}</span>
        </div>
      {/each}
    </div>
  </Card.Root>
</div>
