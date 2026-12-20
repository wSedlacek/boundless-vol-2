<script lang="ts">
  import type { Snippet } from 'svelte';
  import { DEX_BY_I } from '$lib/data';
  import type { FacilityTrainer, FacilityVenue } from '$lib/extras-data';

  let {
    venues,
    venueId,
    query,
    children,
  }: {
    venues: Array<FacilityVenue>;
    venueId: string;
    query: string;
    children: Snippet<[Array<FacilityTrainer>]>;
  } = $props();

  const byVenue = $derived(
    new Map(
      venues.map((venue) => [
        venue.id,
        {
          trainers: venue.trainers,
          rows: venue.trainers.map((trainer) => ({
            search: [trainer.name, trainer.sub, ...trainer.mons.flatMap((mon) => [DEX_BY_I[mon.i]?.n, mon.it])]
              .join('\n')
              .toLowerCase(),
            trainer,
          })),
        },
      ]),
    ),
  );

  let debounced = $state('');

  $effect(() => {
    const trimmed = query.trim().toLowerCase();

    if (!trimmed) {
      debounced = '';
      return;
    }

    const timer = setTimeout(() => {
      debounced = trimmed;
    }, 80);

    return () => {
      clearTimeout(timer);
    };
  });

  const term = $derived(query.trim() ? debounced : '');

  const roster = $derived.by(() => {
    const entry = byVenue.get(venueId);

    if (!entry) {
      return [];
    }

    if (!term) {
      return entry.trainers;
    }

    return entry.rows.filter((row) => row.search.includes(term)).map((row) => row.trainer);
  });
</script>

{@render children(roster)}
