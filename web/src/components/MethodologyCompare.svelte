<script lang="ts">
  import { Table } from '$lib/components/ui/table';
  import SegmentedControl from '$lib/components/layout/SegmentedControl.svelte';
  import data from '../../../research/snapshots/methodology_snapshot.json';
  import { Button } from '$lib/components/ui/button';
  import MethodologyQuadrant from './MethodologyQuadrant.svelte';
  import { studies } from '$lib/methodology-comparison';
  const panels = [
    {
      name: 'Route trainers',
      order: [1, 2, 4, 5, 0, 3, 6],
      columns: ['Party size', 'Held item', 'Priority', 'Pivot', 'Teams', 'Four moves', 'Hazards'],

      note: 'We count active route records and leave out the 18 that represent a milestone. Challenge substitutes the alternate moves and items where available. Parties keep the same size. Unwritten measures the same 974 Act II & III route teams after its trilogy rebuild. Other projects use their own definitions of a regular battle.',
    },
    {
      name: 'Milestone battles',
      order: [0, 1, 4, 5, 2, 3, 6],
      columns: ['Party size', 'Held item', 'Priority', 'Pivot', 'Offense', 'Survival', 'Speed control'],

      note: 'Each of the 62 milestones in the Unwritten base contributes one primary party, using its Challenge version when present. Unwritten spans all 76 trilogy milestones (14 in Act I plus 62 across Acts II & III). A partner, follow-up or alternate starter team gets no extra vote. The other studies count their own milestone records.',
    },
  ] as const;
  let panel = $state(0);
  let column = $state(1);
  let descending = $state<boolean | null>(null);
  const current = $derived(panel === 1 ? panels[1] : panels[0]);
  const maxTeams = Math.max(...data.routes.map((row) => row.values[0] ?? 0));
  // Keep the game order when switching tabs, including a user-defined sort.
  let ordered = $state.raw(studies);
  function sort(i: number) {
    descending = column !== i || descending !== true;
    column = i;
    const key = current.order[i];
    if (key === undefined) {
      return;
    }
    ordered = [...studies].sort((a, b) => {
      const x = a.sets[panel]?.[key];
      const y = b.sets[panel]?.[key];
      if (x === undefined || y === undefined) {
        return Number(x === undefined) - Number(y === undefined);
      }
      return descending ? y - x : x - y;
    });
  }
  function value(n: number, title: string) {
    if (title === 'Teams') {
      return String(n);
    }
    if (title === 'Party size') {
      return n.toFixed(panel === 0 ? 2 : 1);
    }
    return n.toFixed(1) + '%';
  }
  function width(n: number, title: string) {
    if (title === 'Teams') {
      return (100 * n) / maxTeams;
    }
    return (100 * n) / (title === 'Party size' ? 6 : 100);
  }
</script>

<section id="methodology-compare" class="grid gap-4 scroll-mt-[calc(var(--topbar-h)+16px)]">
  <h2>How Pokémon Unwritten compares with other Pokémon games</h2>
  <p class="max-w-3xl">
    We compared 21 ROM hacks across eight generations to see which games put their longest fights on routes and which
    saved them for major opponents. On Challenge, the average route team falls from <span>{data.vol1.routes[1]}</span>
    Pokémon in Boundless Black 2 to <span>{data.routes[1]!.values[1]}</span> in the Unwritten base. At major battles,
    the share of opposing Pokémon holding an item rises from
    <span>{data.vol1.modes.Challenge.bosses[1]}</span>% to <span>{data.bosses[1]!.values[1]}</span>% in the Unwritten
    base and
    <span>{data.bosses[3]!.values[1]}</span>% across Unwritten’s <span>{data.unwritten.milestones}</span> trilogy
    milestones, while Unwritten also raises route held-item coverage to <span>{data.routes[3]!.values[2]}</span>%
    without inflating route party size.
  </p>
  <div
    class="grid grid-cols-2 gap-px overflow-hidden rounded-[8px] border border-solid border-border bg-border tabular-nums sm:grid-cols-4"
  >
    {#each [['15,576', 'trainer records'], ['3,213', 'milestone battles'], ['19,439', 'encounter records'], ['301,472', 'movepool entries']] as stat (stat[1])}
      <div class="bg-card px-3 py-3 text-xs font-medium text-muted-foreground sm:px-4">
        <strong class="mb-0.5 block font-mono text-xl font-extrabold tracking-tight text-foreground sm:text-2xl">
          {stat[0]}
        </strong>{stat[1]}
      </div>
    {/each}
  </div>
  <MethodologyQuadrant />
  <div class="rounded-[8px] border border-solid border-border bg-card shadow-none min-w-0 overflow-hidden">
    <div class="flex flex-wrap items-center gap-2 border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5">
      <SegmentedControl
        label="Comparison"
        options={panels.map((group) => group.name)}
        bind:selected={panel}
        onChange={() => (descending = null)}
      />
    </div>
    <p class="grid px-4 pt-3 pb-3 text-sm text-muted-foreground">
      {#each panels as group, i (group.name)}
        <span class={['col-start-1 row-start-1', panel !== i && 'invisible']} aria-hidden={panel !== i}>
          {group.note}
        </span>
      {/each}
    </p>
    <Table
      regionLabel={current.name + ' comparison'}
      caption={current.name + ' across ROM hacks. Select a column to sort.'}
      class="metrics"
    >
      <thead>
        <tr>
          <th scope="col">
            <Button
              variant="ghost"
              size="auto"
              type="button"
              class="inline-flex h-auto items-center gap-1 bg-transparent p-0 font-inherit text-inherit"
              onclick={() => {
                descending = null;
                ordered = studies;
              }}
            >
              <span>Study order</span>
              <span aria-hidden="true" class="icon-[lucide--rotate-ccw] size-3.5 shrink-0 text-muted-foreground"></span>
            </Button>
          </th>
          {#each current.columns as title, i (title)}
            <th
              scope="col"
              aria-sort={descending === null || column !== i ? 'none' : descending ? 'descending' : 'ascending'}
            >
              <Button
                variant="ghost"
                size="auto"
                type="button"
                class="inline-flex h-auto items-center justify-end gap-1 bg-transparent p-0 font-inherit text-inherit whitespace-normal"
                onclick={() => sort(i)}
              >
                <span>{title}</span>
                <span
                  aria-hidden="true"
                  class={[
                    'size-3.5 shrink-0',
                    column === i && descending !== null
                      ? descending
                        ? 'icon-[lucide--arrow-down] text-foreground'
                        : 'icon-[lucide--arrow-up] text-foreground'
                      : 'icon-[lucide--arrow-up-down] text-muted-foreground/75',
                  ]}
                ></span>
              </Button>
            </th>
          {/each}
        </tr>
      </thead>
      <tbody>
        {#each ordered as row (row.name)}
          {@const values = row.sets[panel]}
          <tr
            class={[
              (row.name.startsWith('Unwritten base ·') || row.name.startsWith('Unwritten ·')) && 'ours',
              row.name.startsWith('Unwritten ·') && 'unwritten',
              row.name.startsWith('Boundless Black 2 ·') && 'baseline',
            ]}
          >
            <th scope="row">{row.name}</th>
            {#each current.columns as title, i (title)}
              <td>
                {#if values}
                  {@const n = values[current.order[i]!]!}
                  <span>{value(n, title)}</span>
                  <div class="track"><div style:width={width(n, title) + '%'}></div></div>
                {:else}
                  <span aria-label="Not reported">-</span>
                  <div class="track invisible"></div>
                {/if}
              </td>
            {/each}
          </tr>
        {/each}
      </tbody>
    </Table>
    <p class="p-4 text-xs text-muted-foreground">
      Select a heading to sort. A dash means no data was reported. Party size is the mean out of six. The other rates
      count Pokémon, once per category. One Pokémon can appear in several categories. These numbers describe team
      composition and do not measure win rates.
    </p>
    <footer class="mx-4 grid gap-3 border-t border-border pt-3 pb-4 sm:grid-cols-2">
      <p>
        <b>Matched samples.</b> We read Boundless Black 2 parties from the Vol. I ROM using the same
        <span>{data.vol1.routes[0]}</span> route records and 62 Act II–III milestone fights. Across the full trilogy,
        Unwritten spans
        <span>{data.vol1.routes[0]}</span> Act II &amp; III route teams plus all
        <span>{data.unwritten.milestones}</span>
        trilogy milestones (<span>{data.unwritten.act1Milestones}</span> in Act I and
        <span>{data.unwritten.act23Milestones}</span>
        across Acts II &amp; III). Both Boundless Black 2 modes share route parties.
      </p>
      <p>
        <b>Default moves.</b> For {data.vol1.default_routes} Boundless Black 2 route parties without explicit moves, we estimate
        the last four moves learned at each Pokémon’s stored level. We leave out difficulty level adjustments, AI and training
        spreads.
      </p>
      <p>
        <b>Priority</b> includes defensive moves such as Protect and Detect alongside faster attacks such as Fake Out.
        <b>Pivot</b>
        includes U-turn, Volt Switch, Baton Pass and Teleport. <b>Hazards</b> counts Stealth Rock, Spikes, Toxic Spikes and
        Sticky Web.
      </p>
      <p>
        <b>Offense</b> includes Choice items, Life Orb and several damage boosters. <b>Survival</b> includes resist
        berries, Focus Sash, Eviolite and recovery items such as Leftovers. <b>Speed control</b> includes Choice Scarf, Trick
        Room, paralysis and moves such as Bulldoze.
      </p>
      <p class="sm:col-span-2">
        We reused the study’s exact name lists. Abbreviated names can escape those counts. Different generations,
        encounter lengths and documentation coverage also affect the comparison. Blaze Black 2 Redux 1.4 is a separate
        project. The milestone study has no Emerald Kaizo row.
      </p>
    </footer>
  </div>
  <h3>How much do species change?</h3>
  <Table
    framed
    regionLabel="Species changes by creator group"
    caption="Species edits in Pokémon Unwritten, Boundless Black 2 and four historical creator groups"
    class="species-table"
  >
    <thead>
      <tr>
        <th scope="col">Creator group</th><th scope="col">Mean BST gain</th><th scope="col">Median gain</th><th
          scope="col"
        >
          Type changed
        </th><th scope="col">Ability changed</th>
      </tr>
    </thead>
    <tbody>
      {#each [data.vol2, data.vol1.species, ...data.groups] as group (group.name)}
        <tr class={[group.name === data.vol2.name && 'ours', group.name === data.vol1.species.name && 'baseline']}>
          <th scope="row">{group.name}</th>
          <td>
            <span class="species-k">Mean BST gain</span>+{group.mean.toFixed(1)}
          </td>
          <td>
            <span class="species-k">Median gain</span>+{group.median}
          </td>
          <td>
            <span class="species-k">Type changed</span>{group.retype.toFixed(1)}%
          </td>
          <td>
            <span class="species-k">Ability changed</span>{group.ability === null
              ? 'Varies'
              : group.ability.toFixed(1) + '%'}
          </td>
        </tr>
      {/each}
    </tbody>
  </Table>
  <footer class="grid gap-2">
    <p>
      Base stat total (BST) adds the six base stats. The study counts edits that change BST, typing or the first
      ability. The ability column then checks all three slots, including hidden abilities. A replacement counts even
      when the total stays the same. We use the upper middle value for the median.
    </p>
    <p>
      Compared with Black 2, {data.vol2.count} Gen I–V base forms meet that filter in Pokémon Unwritten and {data.vol1
        .species.count} in Boundless Black 2. Each percentage uses its own qualifying group. Later generations and alternate
      forms have different baselines, so we leave them out here. The other rows pool the original study’s games by creator
      group. “Varies” means no single rate was published.
    </p>
  </footer>
</section>

<style>
  section :global(.metrics) {
    table-layout: fixed;
    min-width: 850px;
  }
  :global(.metrics) th:first-child {
    width: 22%;
  }
  :global(.metrics) thead :global(button) {
    white-space: normal;
    line-height: 1.2;
    min-height: 3.5em;
  }
  :global(.metrics) td,
  :global(.metrics) th {
    padding-inline: 8px;
  }
  section :global(table.metrics),
  section :global(table.species-table) {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    font-size: var(--method-label);
    font-variant-numeric: tabular-nums;
    text-align: right;
  }
  td,
  th {
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
  }
  th:first-child {
    position: sticky;
    left: 0;
    z-index: 1;
    background: var(--card);
    text-align: left;
    white-space: normal;
    min-width: 135px;
    box-shadow: 1px 0 var(--border);
  }
  thead th,
  thead th:first-child {
    background: var(--surface-elevated);
    font-size: var(--method-label);
  }
  tr.baseline,
  tr.baseline th {
    background: color-mix(in oklch, var(--teal-fg) 10%, var(--card));
    font-weight: 700;
  }
  tr.ours,
  tr.ours th {
    background: color-mix(in oklch, var(--primary) 11%, var(--card));
    font-weight: 700;
  }
  tr.unwritten,
  tr.unwritten th {
    background: color-mix(in oklch, var(--violet-border) 11%, var(--card));
    font-weight: 700;
  }
  .track {
    height: 4px;
    min-width: 54px;
    background: var(--surface-elevated);
    margin-top: 4px;
    border-radius: 3px;
    overflow: hidden;
  }
  .track div {
    background: var(--info-fg);
    height: 100%;
  }
  .ours .track div {
    background: var(--primary);
  }
  .unwritten .track div {
    background: var(--violet-border);
  }
  .species-k {
    display: none;
  }
  @media (max-width: 640px) {
    :global(.species-table) thead {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }
    :global(.species-table) tbody {
      display: grid;
    }
    :global(.species-table) tr {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      border-bottom: 1px solid var(--border);
    }
    :global(.species-table) tr:last-child {
      border-bottom: 0;
    }
    :global(.species-table) th[scope='row'] {
      grid-column: 1 / -1;
      position: static;
      min-width: 0;
      box-shadow: none;
      padding: 10px 12px 6px;
      border-bottom: 0;
      font-weight: 700;
    }
    :global(.species-table) td {
      text-align: left;
      white-space: normal;
      padding: 4px 12px 10px;
      border-bottom: 0;
    }
    .species-k {
      display: block;
      font-size: 0.6875rem;
      font-weight: 500;
      color: var(--muted-foreground);
    }
  }
</style>
