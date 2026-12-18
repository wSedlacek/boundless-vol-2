<script lang="ts">
  import { createCollection, eq, ilike, localOnlyCollectionOptions, useLiveQuery } from '@tanstack/svelte-db';
  import { createDebouncedValue } from '@tanstack/svelte-pacer';
  import { untrack } from 'svelte';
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

  // Query owns the immutable ROM snapshot. Index just the searchable fields once per visit.
  const rows = untrack(() =>
    venues.flatMap((venue) =>
      venue.trainers.map((trainer, position) => ({
        venue: venue.id,
        position,
        key: `${venue.id}/${trainer.id}`,
        search: [trainer.name, trainer.sub, ...trainer.mons.flatMap((mon) => [DEX_BY_I[mon.i]?.n, mon.it])].join('\n'),
        trainer,
      })),
    ),
  );

  const trainers = createCollection(
    localOnlyCollectionOptions({
      initialData: rows,
      getKey: (row: (typeof rows)[number]) => row.key,
    }),
  );

  const [debouncedQuery] = createDebouncedValue(() => query.trim(), { wait: 80 });
  const term = $derived(query.trim() && debouncedQuery());

  const matches = useLiveQuery(
    (builder) =>
      builder
        .from({ trainers })
        .where(({ trainers: row }) => eq(row.venue, venueId))
        .where(({ trainers: row }) => ilike(row.search, `%${term}%`))
        .orderBy(({ trainers: row }) => row.position, 'asc'),
    [(): string => venueId, (): string => term],
  );

  // LIKE treats percent and underscore as wildcards. Keep user searches literal.
  const roster = $derived.by(() => {
    const results = matches.data;

    if (!/[%_]/u.test(term)) {
      return results.map((row) => row.trainer);
    }

    return results.filter((row) => row.search.toLowerCase().includes(term.toLowerCase())).map((row) => row.trainer);
  });
</script>

{@render children(roster)}
