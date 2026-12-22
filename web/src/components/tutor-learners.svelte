<script lang="ts">
  import SearchField from '$lib/components/layout/SearchField.svelte';
  import { createVirtualizer } from '@tanstack/svelte-virtual';
  import { untrack, tick } from 'svelte';
  import { fromStore } from 'svelte/store';
  import { Button } from '$lib/components/ui/button';
  import { DEX_BY_PERSONAL_INDEX } from '$lib/data';
  import { MON_IMG, BLANK_GIF } from '$lib/assets';
  import type { TutorMoveEntry } from '$lib/extras-data';

  let { move, openMon }: { move: TutorMoveEntry; openMon: (id: number) => void } = $props();
  let query = $state('');
  let viewport: HTMLDivElement | null = null;
  let width = $state(0);
  const columns = $derived(Math.max(1, Math.floor(width / 142)));
  const term = $derived(query.trim().toLowerCase());
  const roster = $derived(move.compat.map((id) => DEX_BY_PERSONAL_INDEX[id]).filter((mon) => mon !== undefined));
  const names = $derived(roster.map((mon) => mon.n.toLowerCase()));
  const learners = $derived(term ? roster.filter((_, index) => names[index]?.includes(term)) : roster);
  const count = $derived(Math.ceil(learners.length / columns));
  const rowHeight = 52;

  const virtual = fromStore(
    createVirtualizer<HTMLDivElement, HTMLDivElement>({
      count: 0,
      getScrollElement: () => viewport,
      estimateSize: () => rowHeight,
      overscan: 3,
    }),
  );

  $effect(() => {
    const rows = count;
    untrack(() => virtual.current.setOptions({ count: rows }));
  });

  let active = $state(0);

  function filter(value: string): void {
    query = value;
    active = 0;
    if (viewport) {
      viewport.scrollTop = 0;
    }
  }

  async function navigate(event: KeyboardEvent, index: number): Promise<void> {
    const targets: Record<string, number> = {
      ArrowLeft: index - 1,
      ArrowRight: index + 1,
      ArrowUp: index - columns,
      ArrowDown: index + columns,
      Home: 0,
      End: learners.length - 1,
    };

    if (!Object.hasOwn(targets, event.key)) {
      return;
    }

    event.preventDefault();
    active = Math.min(learners.length - 1, Math.max(0, targets[event.key] ?? index));
    virtual.current.scrollToIndex(Math.floor(active / columns));
    await tick();
    requestAnimationFrame(() =>
      viewport?.querySelector<HTMLButtonElement>(`[data-learner="${active}"]`)?.focus({ preventScroll: true }),
    );
  }

  const visible = $derived(virtual.current.getVirtualItems());

  const tabIndex = $derived(
    visible.some((row) => row.index === Math.floor(active / columns)) ? active : (visible[0]?.index ?? 0) * columns,
  );
</script>

<div id="tutor-learners" class="tutor-compat-grid min-w-0 p-4">
  <div class="mb-4 flex items-center justify-between gap-2">
    <div>
      <div class="mb-1 text-[10px] font-bold tracking-widest text-muted-foreground uppercase">Compatible Pokémon</div>
      <h3 class="m-0! text-lg leading-6 font-bold tracking-tight text-foreground">{move.name}</h3>
    </div>
    <span
      role="status"
      class="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-bold text-amber-800 dark:text-primary tabular-nums"
    >
      {learners.length.toLocaleString()}
    </span>
  </div>
  <div class="relative mb-3">
    <span
      aria-hidden="true"
      class="icon-[lucide--search] absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
    ></span>
    <SearchField
      class="h-10 w-full pl-9"
      label={`Search Pokémon that learn ${move.name}`}
      placeholder="Find Pokémon…"
      value={query}
      oninput={(event) => filter(event.currentTarget.value)}
      onkeydown={(event) => {
        if (event.key === 'Escape' && !query)
          document.querySelector<HTMLButtonElement>(`#tutor-${move.id} [aria-expanded]`)?.focus();
      }}
    />
  </div>
  {#if !learners.length}<p class="py-4 text-center text-sm text-muted-foreground">No matching Pokémon.</p>{/if}
  <div
    bind:this={viewport}
    bind:clientWidth={width}
    class="relative max-h-64 overflow-y-auto overscroll-contain min-[960px]:h-[clamp(10rem,calc(100dvh-var(--hdr-offset)-11rem),34rem)] min-[960px]:max-h-none"
    role="group"
    aria-label={`Pokémon that learn ${move.name}. Use arrow keys, Home or End to navigate.`}
  >
    <div class="relative" style:height={`${virtual.current.getTotalSize()}px`}>
      {#each visible as row (row.key)}
        <div
          class="absolute inset-x-0 top-0 grid gap-1 p-1"
          style:grid-template-columns={`repeat(${columns},minmax(0,1fr))`}
          style:transform={`translateY(${row.start}px)`}
        >
          {#each learners.slice(row.index * columns, (row.index + 1) * columns) as mon, offset (mon.i)}
            {@const index = row.index * columns + offset}
            <Button
              variant="ghost"
              size="auto"
              class="tutor-mon-chip h-11! min-w-0 justify-start gap-2! rounded-lg! border-transparent! bg-transparent! px-1.5! text-xs! font-medium! hover:bg-muted!"
              data-learner={index}
              tabindex={index === tabIndex ? 0 : -1}
              onfocus={() => (active = index)}
              onkeydown={(event) => navigate(event, index)}
              onclick={() => openMon(mon.i)}
              title={mon.n}
            >
              <img
                src={MON_IMG[mon.s] || BLANK_GIF}
                alt=""
                width="32"
                height="32"
                class="size-8 shrink-0"
                loading="lazy"
              />
              <span class="truncate">{mon.n}</span>
            </Button>
          {/each}
        </div>
      {/each}
    </div>
  </div>
</div>
