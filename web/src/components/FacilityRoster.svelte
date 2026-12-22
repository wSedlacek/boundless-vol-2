<script lang="ts">
  import type { Snippet } from 'svelte';
  import { DEX_BY_PERSONAL_INDEX } from '$lib/data';
  import { getLang } from '$lib/i18n';
  import { towerAreas, towerNames } from '$lib/tower-areas';
  import type { FacilityRow, TowerPool } from '$lib/tower-areas';
  import type { FacilityVenue } from '$lib/extras-data';

  let {
    venues,
    towerPool = [],
    venueId,
    query,
    children,
  }: {
    venues: Array<FacilityVenue>;
    towerPool?: TowerPool | undefined;
    venueId: string;
    query: string;
    children: Snippet<[Array<FacilityRow>]>;
  } = $props();

  const areas = $derived(venueId === 'tower' ? towerAreas(towerPool) : null);
  const byVenue = $derived(
    new Map(
      venues.map((venue) => [
        venue.id,
        {
          trainers: venue.trainers,
          rows: venue.trainers.map((trainer) => ({
            search: [
              trainer.name,
              trainer.sub,
              ...trainer.mons.flatMap((mon) => [DEX_BY_PERSONAL_INDEX[mon.i]?.n, mon.it]),
            ]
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

  const roster = $derived.by((): FacilityRow[] => {
    const entry = byVenue.get(venueId);

    if (!entry) {
      return [];
    }

    if (areas) {
      return entry.rows.flatMap(({ trainer, search }) => {
        const area = areas?.get(trainer.id);
        if (!area) {
          return search.includes(term) ? [trainer] : [];
        }
        if (
          !term ||
          search.includes(term) ||
          towerNames[getLang()][area.key].toLowerCase().includes(term) ||
          towerNames.en[area.key].toLowerCase().includes(term) ||
          area.floor.toLowerCase() === term
        ) {
          return [{ ...trainer, area }];
        }
        const trainers = area.trainers.filter(([tid, , , name, ids]) =>
          [name, '#' + tid, ...ids.map((id) => DEX_BY_PERSONAL_INDEX[id]?.n ?? '#' + id)]
            .join(' ')
            .toLowerCase()
            .includes(term),
        );
        return trainers.length ? [{ ...trainer, area: { ...area, trainers }, matchedPool: true }] : [];
      });
    }

    if (!term) {
      return entry.trainers;
    }

    return entry.rows.filter((row) => row.search.includes(term)).map((row) => row.trainer);
  });
</script>

{@render children(roster)}
