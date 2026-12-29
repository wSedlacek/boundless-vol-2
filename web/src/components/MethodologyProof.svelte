<script lang="ts">
  import { Table } from '$lib/components/ui/table';
  import data from '../../../research/snapshots/methodology_snapshot.json';
  import { Button } from '$lib/components/ui/button';
  import Asset from './MethodologyAsset.svelte';
  import {
    aiMatrix,
    answerCounts,
    fieldNotes,
    firstEncounterChance,
    guideCopy as copy,
    roxieAreas,
    virbankYards,
  } from '$lib/methodology';

  const oddsNotes = [copy.none, copy.one, copy.two, copy.all];
  let yardChance = $state<number>(virbankYards[0].chance);
  const areas = $derived([{ ...roxieAreas[0], chance: yardChance }, ...roxieAreas.slice(1)]);
  const fullChance = $derived(firstEncounterChance(areas.map((area) => area.chance)));
  let available = $state(roxieAreas.map(() => true));
  const rolls = $derived(areas.flatMap((area, i) => (available[i] ? [area.chance] : [])));
  const chance = $derived(firstEncounterChance(rolls));

  // Opening 30,000-run simulation dumbbell geometry
  const sim = data.openingSim;
  const simW = 540;
  const simH = 190;
  const simPadL = 94;
  const simPadR = 44;
  const simPadT = 24;
  const simPlotW = simW - simPadL - simPadR;
  const simX = (wipes: number) => simPadL + ((wipes - 480) / (640 - 480)) * simPlotW;

  // Unova Gym reliability dumbbell geometry
  const gyms = data.gymFloors;
  const gymW = 540;
  const gymH = 266;
  const gymPadL = 82;
  const gymPadR = 46;
  const gymPadT = 22;
  const gymPlotW = gymW - gymPadL - gymPadR;
  const gymX = (pct: number) => gymPadL + (pct / 80) * gymPlotW;
</script>

{#snippet stableNote(choices: string[], active: number)}
  <span class="grid">
    {#each choices as choice, index (choice)}
      <span class={['col-start-1 row-start-1', { invisible: index !== active }]}>{choice}</span>
    {/each}
  </span>
{/snippet}

<section id="methodology-odds" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5 lg:grid-cols-2">
  <h2>What happens if you miss a catch?</h2>
  <p class="col-span-full max-w-3xl">
    In a Nuzlocke run, you usually get just one chance to catch a Pokémon in each area. If the first encounter is a
    different species than you hoped for, you need another way to prepare. We simulate the early battles and calculate
    encounter odds separately so you can see how much each result depends on the Pokémon you find.
  </p>

  <!-- Opening 30,000-run simulation paired dumbbell chart -->
  <figure class="grid gap-0 overflow-hidden rounded-[8px] border border-border bg-card p-0! shadow-none">
    <div class="border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5">
      <h3>How often the whole team fainted on Challenge</h3>
      <p class="pt-0.5 text-xs text-muted-foreground">
        We simulated the opening 30,000 times across all modes. This comparison uses 1,000 matched pairs of Challenge
        runs per starter. In the revised version, Wooloo learns Double Kick at level 13 and Purrloin learns Snarl at
        level 11.
      </p>
    </div>
    <div class="overflow-x-auto p-4">
      <svg
        viewBox="0 0 {simW} {simH}"
        class="h-auto w-full min-w-[340px]"
        role="img"
        aria-label="Opening simulation Challenge wipes per 1,000 runs before and after learnset changes: Snivy dropped from 554 to 528, Tepig from 599 to 568, and Oshawott from 606 to 584, reducing total wipes from 1,759 to 1,680."
      >
        {#each [500, 550, 600] as tick (tick)}
          <line
            x1={simX(tick)}
            y1={simPadT}
            x2={simX(tick)}
            y2={simH - 36}
            stroke="var(--border)"
            stroke-dasharray="3 3"
          />
          <text
            x={simX(tick)}
            y={simH - 22}
            text-anchor="middle"
            fill="var(--muted-foreground)"
            font-size="10.5"
            font-family="var(--font-mono)"
          >
            {tick}
          </text>
        {/each}

        {#each sim.starters as row, i (row.name)}
          {@const y = simPadT + 22 + i * 38}
          {@const x1 = simX(row.before)}
          {@const x2 = simX(row.after)}
          <text x={simPadL - 10} y={y + 4} text-anchor="end" fill="var(--foreground)" font-size="12" font-weight="700">
            {row.name}
          </text>
          <line x1={x2} y1={y} x2={x1} y2={y} stroke="#14b8a6" stroke-width="3" stroke-linecap="round" />
          <circle cx={x1} cy={y} r="5.5" fill="var(--card)" stroke="var(--muted-foreground)" stroke-width="2.25" />
          <circle cx={x2} cy={y} r="5.5" fill="#14b8a6" stroke="var(--card)" stroke-width="1.5" />
          <text x={x1 + 9} y={y + 4} fill="var(--muted-foreground)" font-size="10.5" font-family="var(--font-mono)">
            {row.before}
          </text>
          <text
            x={x2 - 9}
            y={y + 4}
            text-anchor="end"
            fill="var(--foreground)"
            font-size="11"
            font-weight="750"
            font-family="var(--font-mono)"
          >
            {row.after}
          </text>
        {/each}

        <g transform="translate({simPadL}, {simH - 4})" font-size="10.5" font-weight="650">
          <circle cx="5" cy="-4" r="4.5" fill="var(--card)" stroke="var(--muted-foreground)" stroke-width="2" />
          <text x="15" y="0" fill="var(--muted-foreground)">Before ({sim.totalBefore.toLocaleString('en-US')})</text>
          <circle cx="145" cy="-4" r="4.5" fill="#14b8a6" />
          <text x="155" y="0" fill="var(--foreground)">After ({sim.totalAfter.toLocaleString('en-US')} wipes)</text>
        </g>
      </svg>
    </div>
    <figcaption class="border-t border-border bg-[var(--background)]/55 px-4 py-2.5">
      With the two attacks available earlier, <span>{sim.totalBefore - sim.totalAfter}</span> fewer teams lost every
      Pokémon across the 3,000 Challenge comparisons. All three starters benefited. On Normal, the number of teams that
      finished without losing a Pokémon rose from
      <span>{sim.normalDeathlessBefore} to {sim.normalDeathlessAfter}</span>. No Normal team lost all its Pokémon.
    </figcaption>
  </figure>

  <!-- Unova Gym Reliability Range Dumbbell Chart -->
  <figure class="grid gap-0 overflow-hidden rounded-[8px] border border-border bg-card p-0! shadow-none">
    <div class="border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5">
      <h3>Your chances of finding a useful first encounter before each Gym</h3>
      <p class="pt-0.5 text-xs text-muted-foreground">
        For each Gym we use the season with the lowest odds. Compare your chances in ordinary grass with every area
        available and with the most useful area removed.
      </p>
    </div>
    <div class="overflow-x-auto p-4">
      <svg
        viewBox="0 0 {gymW} {gymH}"
        class="h-auto w-full min-w-[340px]"
        role="img"
        aria-label="First-encounter counter probability floors across all eight Unova Gyms comparing full area access against losing the single strongest encounter location."
      >
        {#each [0, 20, 40, 60, 80] as tick (tick)}
          <line
            x1={gymX(tick)}
            y1={gymPadT}
            x2={gymX(tick)}
            y2={gymH - 36}
            stroke="var(--border)"
            stroke-dasharray="3 3"
          />
          <text
            x={gymX(tick)}
            y={gymH - 22}
            text-anchor="middle"
            fill="var(--muted-foreground)"
            font-size="10.5"
            font-family="var(--font-mono)"
          >
            {tick}%
          </text>
        {/each}

        {#each gyms as g, i (g.name)}
          {@const y = gymPadT + 14 + i * 26}
          {@const xLoss = gymX(g.afterLoss)}
          {@const xFull = gymX(g.full)}
          <text
            x={gymPadL - 10}
            y={y + 4}
            text-anchor="end"
            fill="var(--foreground)"
            font-size="11.5"
            font-weight="700"
          >
            {g.name}
          </text>
          <line x1={xLoss} y1={y} x2={xFull} y2={y} stroke="var(--info-fg)" stroke-width="2.5" stroke-linecap="round" />
          <circle cx={xLoss} cy={y} r="4.5" fill="#f59e0b" stroke="var(--card)" stroke-width="1.25" />
          <circle cx={xFull} cy={y} r="5" fill="#0ea5e9" stroke="var(--card)" stroke-width="1.5" />
          <text
            x={xFull + 8}
            y={y + 4}
            fill="var(--foreground)"
            font-size="10.5"
            font-weight="700"
            font-family="var(--font-mono)"
          >
            {g.full.toFixed(1)}%
          </text>
        {/each}

        <g transform="translate({gymPadL}, {gymH - 4})" font-size="10.5" font-weight="650">
          <circle cx="5" cy="-4" r="4" fill="#f59e0b" />
          <text x="14" y="0" fill="var(--foreground)">After losing strongest area</text>
          <circle cx="192" cy="-4" r="4.5" fill="#0ea5e9" />
          <text x="202" y="0" fill="var(--foreground)">All ordinary grass areas</text>
        </g>
      </svg>
    </div>
    <figcaption class="border-t border-border bg-[var(--background)]/55 px-4 py-2.5">
      We set a minimum chance for each of those two situations at every Unova Gym. The chart only counts grass
      encounters. Before Clay, for instance, gifts, trades and moves you can teach with TMs give you other ways to
      prepare.
    </figcaption>
  </figure>

  <!-- Interactive Roxie calculator + 62-milestone answer distribution -->
  <div class="flex min-w-0 flex-col gap-3">
    <h3>{copy.odds}</h3>
    <p>{copy.story}</p>
    <figure class="w-full rounded-[8px] border border-border bg-card shadow-none">
      <h3>{copy.coverage}</h3>
      <p class="pt-1 pb-2 text-xs text-muted-foreground">{copy.distribution}</p>
      {#each answerCounts as row (row.answers)}
        <div class="mt-2 grid grid-cols-[auto_1fr_2ch] items-center gap-3 text-sm tabular-nums">
          <span>{row.answers} {copy.unit}</span>
          <div class="h-1.5 overflow-hidden rounded-[2px] bg-[var(--surface-elevated)]">
            <div class="h-full rounded-[2px] bg-sky-500" style:width={(row.battles / 62) * 100 + '%'}></div>
          </div>
          <b class="text-right">{row.battles}</b>
        </div>
      {/each}
      <figcaption class="pt-4">{copy.meaning}</figcaption>
    </figure>
    <div
      class="rounded-[6px] border border-solid border-border border-l-[3px] border-l-teal-600 bg-card px-4 py-3 text-sm dark:border-l-teal-400"
    >
      <strong class="text-foreground">What the odds leave out</strong>
      <p class="mt-1 text-muted-foreground">{copy.limit}</p>
      <p class="mt-2 text-muted-foreground">
        Both yards count as Virbank Complex, so you can choose only one for your first encounter. For this strategy,
        only the standard form of Growlithe has the traits we need.
      </p>
    </div>
  </div>

  <figure id="methodology-roxie-calc" class="rounded-[8px] border border-border bg-card shadow-none">
    <h3>Roxie encounter calculator</h3>
    <p class="pt-1 pb-3 text-sm text-muted-foreground">{copy.prompt}</p>
    <fieldset class="m-0 mb-3 min-w-0 border-0 p-0">
      <legend class="pb-2 text-sm font-bold">Virbank Complex · ordinary grass</legend>
      <div class="flex flex-wrap gap-2">
        {#each virbankYards as option (option.name)}
          <label
            class="flex cursor-pointer items-center gap-2 rounded-[6px] border border-solid border-border bg-[var(--surface-elevated)] px-2.5 py-1.5 text-sm"
          >
            <input type="radio" bind:group={yardChance} value={option.chance} />
            {option.name} · {option.chance}%
          </label>
        {/each}
      </div>
    </fieldset>
    <div class="mb-2 grid auto-rows-fr gap-2">
      {#each areas as area, i (area.name)}
        <Button
          variant="outline"
          size="default"
          aria-pressed={available[i]}
          onclick={() => (available[i] = !available[i])}
          class="h-full w-full flex-col items-stretch justify-center gap-0 whitespace-normal px-3 py-2 text-left aria-pressed:border-teal-600 aria-pressed:bg-teal-500/10"
        >
          <span class="flex items-center gap-2">
            <span
              aria-hidden="true"
              class={[
                'size-5 shrink-0',
                available[i] ? 'icon-[lucide--square-check] text-teal-700 dark:text-teal-400' : 'icon-[lucide--square]',
              ]}
            ></span>
            <b class="min-w-0 flex-1">{area.name}</b>
            <strong class="tabular-nums">{area.chance}%</strong>
          </span>
          <span class="flex flex-wrap gap-x-2 text-xs leading-relaxed text-muted-foreground">
            {#each area.options.split(' · ') as name (name)}
              <Asset kind="pokemon" {name} link={false} size={24} />
            {/each}
          </span>
        </Button>
      {/each}
    </div>
    <div aria-live="polite" aria-atomic="true" class="pt-2">
      <div class="flex items-center gap-4">
        <strong class="grid shrink-0 text-3xl font-black text-teal-800 tabular-nums dark:text-teal-300">
          <span class="invisible col-start-1 row-start-1" aria-hidden="true">{fullChance}%</span>
          <span class="col-start-1 row-start-1">{chance}%</span>
        </strong><span class="text-sm font-bold">
          {copy.chance}
        </span>
      </div>
      <div class="my-3 h-2 overflow-hidden rounded-[2px] bg-[var(--surface-elevated)]">
        <div class="h-full rounded-[2px] bg-teal-500 motion-safe:transition-[width]" style:width={chance + '%'}></div>
      </div>
      <p class="text-sm leading-relaxed">{@render stableNote(oddsNotes, rolls.length)}</p>
    </div>
  </figure>

  <footer class="study-notes col-span-full grid min-w-0 gap-3 border-t border-border pt-3">
    <h3>{copy.cases}</h3>
    <div class="grid gap-4 sm:grid-cols-2">
      {#each fieldNotes as [question, example, result] (question)}
        <div class="grid content-start gap-2">
          <p><strong class="block pb-1 text-foreground">{question}</strong> {example}</p>
          <p>{result}</p>
        </div>
      {/each}
    </div>
  </footer>
</section>

<section id="methodology-battle-ai" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5">
  <h2>How opposing trainers choose a move</h2>
  <p class="max-w-3xl">
    A knockout can look certain until Focus Sash leaves the target with one hit point. The Sturdy ability can do the
    same thing. Both require full health, so a trainer needs to consider any damage the target has already taken. We
    checked 14 rules like this across {data.aiCounts.vol2Trainers.toLocaleString('en-US')} active Unwritten trainer teams
    ({data.aiCounts.vol2Pokemon.toLocaleString('en-US')} Pokémon, including {data.aiCounts.vol2FocusSash} holding Focus Sash
    and {data.aiCounts.vol2Sturdy} with Sturdy) and
    {data.aiCounts.unwrittenTrainers.toLocaleString('en-US')} authored Unwritten teams ({data.aiCounts.unwrittenPokemon.toLocaleString(
      'en-US',
    )} Pokémon, including {data.aiCounts.unwrittenFocusSash}
    with Focus Sash across all three acts).
  </p>

  <Table
    framed
    regionLabel="Battle AI capabilities by difficulty mode"
    caption="Battle AI decision rules across Easy, Normal and Challenge modes"
    class="ai-matrix w-full border-collapse text-left text-sm"
  >
    <thead class="max-sm:sr-only">
      <tr
        class="border-b border-border bg-[var(--background)]/60 font-mono text-[11px] font-bold tracking-[0.06em] uppercase text-muted-foreground"
      >
        <th scope="col" class="px-4 py-3">AI capability</th>
        <th scope="col" class="px-4 py-3">Easy</th>
        <th scope="col" class="px-4 py-3">Normal</th>
        <th scope="col" class="px-4 py-3">Challenge</th>
      </tr>
    </thead>
    <tbody class="divide-y divide-border max-sm:block">
      {#each aiMatrix as row (row.capability)}
        <tr
          class={[
            'max-sm:grid max-sm:gap-2 max-sm:px-4 max-sm:py-3',
            row.capability.startsWith('Can it see') && 'bg-[var(--surface-elevated)]/50 font-semibold',
          ]}
        >
          <th scope="row" class="px-4 py-3 font-bold text-foreground max-sm:p-0">{row.capability}</th>
          {#each [['Easy', row.easy], ['Normal', row.normal], ['Challenge', row.challenge]] as [mode, rule] (mode)}
            <td
              class="px-4 py-3 text-muted-foreground max-sm:grid max-sm:grid-cols-[5rem_minmax(0,1fr)] max-sm:gap-3 max-sm:p-0"
            >
              <span class="font-mono text-[11px] leading-5 font-bold tracking-[0.06em] uppercase sm:hidden">
                {mode}
              </span>
              {rule}
            </td>
          {/each}
        </tr>
      {/each}
    </tbody>
  </Table>

  <div class="grid gap-4 lg:grid-cols-2">
    <div class="rounded-[8px] border border-solid border-border bg-card p-4 text-[13.5px] leading-relaxed sm:p-5">
      <h3 class="pb-2 text-foreground">Can the opponent predict your next move?</h3>
      <p class="text-muted-foreground">{copy.distinction}</p>
      <p class="pt-2 text-muted-foreground">{copy.prediction}</p>
    </div>
    <div class="rounded-[8px] border border-solid border-border bg-card p-4 text-[13.5px] leading-relaxed sm:p-5">
      <h3 class="pb-2 text-foreground">{copy.speed}</h3>
      <p class="text-muted-foreground">
        <b class="text-foreground">{copy.slow}:</b>
        {copy.first} <b class="text-foreground">{copy.fast}:</b>
        {copy.second}
      </p>
      <p
        class="mt-3 rounded-[6px] border border-border border-l-[3px] border-l-[var(--milestone-border)] bg-[var(--surface-elevated)] p-3 text-foreground"
      >
        {copy.priority}
      </p>
    </div>
  </div>
</section>
