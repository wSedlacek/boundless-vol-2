<script lang="ts">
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
  <h2>Simulating runs & proving every boss is beatable</h2>
  <p class="col-span-full max-w-3xl">
    A counter listed on a wiki means nothing if a Nuzlocke player can barely roll it or if one starter wipes far more
    often than the others. We test solvability with both exact first-encounter probability math across all four seasons
    and 30,000-run opening simulations against the compiled ROM.
  </p>

  <!-- Opening 30,000-run simulation paired dumbbell chart -->
  <figure class="grid gap-0 overflow-hidden rounded-[8px] border border-border bg-card p-0! shadow-none">
    <div class="border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5">
      <h3>Opening 30,000-run simulation · Challenge wipes</h3>
      <p class="pt-0.5 text-xs text-muted-foreground">
        1,000 matched seeds per starter · Wooloo Double Kick (Lv 13) & Purrloin Snarl (Lv 11)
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
      Across 3,000 matched Challenge runs, moving two early attacks cut modeled wipes by {sim.totalBefore -
        sim.totalAfter} across every starter while lifting Normal deathless clears from {sim.normalDeathlessBefore.toLocaleString(
        'en-US',
      )} to {sim.normalDeathlessAfter.toLocaleString('en-US')} (with zero Normal wipes).
    </figcaption>
  </figure>

  <!-- Unova Gym Reliability Range Dumbbell Chart -->
  <figure class="grid gap-0 overflow-hidden rounded-[8px] border border-border bg-card p-0! shadow-none">
    <div class="border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5">
      <h3>Unova Gym first-encounter reliability floors</h3>
      <p class="pt-0.5 text-xs text-muted-foreground">
        Worst-season ordinary grass odds · Full access vs. losing your strongest area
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
      Every Unova Gym enforces two independent probability floors in code. Lower ordinary-grass gyms like Clay pair
      their grass pools with guaranteed gifts, trades and TMs along the route.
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
        Both Virbank yards share one encounter. Only standard Growlithe counts toward this plan.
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
  <h2>Co-designed Battle AI (14 codified AI laws)</h2>
  <p class="max-w-3xl">
    Clever teams fall flat if the battle engine does not understand how to pilot them. We cross-referenced all 1,139
    Vol. II trainer records (3,125 Pokémon, including 61 Focus Sash and 69 Sturdy sets) directly against the battle AI
    hooks, codifying 14 AI laws so opponents recognize survival items, safe setup, purposeful pivots and Doubles partner
    safety without ever reading your button press.
  </p>

  <div
    class="min-w-0 overflow-x-auto rounded-[8px] border border-solid border-border bg-card shadow-none"
    role="region"
    aria-label="Battle AI capabilities by difficulty mode"
  >
    <table class="ai-matrix w-full border-collapse text-left text-sm">
      <caption class="sr-only">Battle AI decision rules across Easy, Normal and Challenge modes</caption>
      <thead>
        <tr
          class="border-b border-border bg-[var(--background)]/60 font-mono text-[11px] font-bold tracking-[0.06em] uppercase text-muted-foreground"
        >
          <th scope="col" class="px-4 py-3">AI capability</th>
          <th scope="col" class="px-4 py-3">Easy</th>
          <th scope="col" class="px-4 py-3">Normal</th>
          <th scope="col" class="px-4 py-3">Challenge</th>
        </tr>
      </thead>
      <tbody class="divide-y divide-border">
        {#each aiMatrix as row (row.capability)}
          <tr class={row.capability.startsWith('Input reading') ? 'bg-[var(--surface-elevated)]/50 font-semibold' : ''}>
            <th scope="row" class="px-4 py-3 font-bold text-foreground">{row.capability}</th>
            <td class="px-4 py-3 text-muted-foreground">{row.easy}</td>
            <td class="px-4 py-3 text-muted-foreground">{row.normal}</td>
            <td class="px-4 py-3 text-muted-foreground">{row.challenge}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>

  <div class="grid gap-4 lg:grid-cols-2">
    <div class="rounded-[8px] border border-solid border-border bg-card p-4 text-[13.5px] leading-relaxed sm:p-5">
      <h3 class="pb-2 text-foreground">Fair forecasting, zero cheating</h3>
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
