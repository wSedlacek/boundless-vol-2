<script lang="ts">
  import { story } from '$lib/campaign-story';
  import data from '../../../research/snapshots/methodology_snapshot.json';
  import { MOVE_EXPANSION_STEPS } from '../lib/features-data';

  import { required } from '$lib/required';
  let curveTab = $state<'levels' | 'ev'>('ev');

  const stops = data.campaign;
  const chartW = 760;
  const chartH = 294;
  const padL = 46;
  const padR = 24;
  const padT = 50;
  const padB = 48;
  const plotW = chartW - padL - padR;
  const plotH = chartH - padT - padB;

  const xPos = (i: number) => padL + (i / (stops.length - 1)) * plotW;
  const yLevel = (lv: number) => padT + plotH - (lv / 100) * plotH;
  const yEv = (ev: number) => padT + plotH - (ev / 520) * plotH;

  // Exact binary-verified level caps across all 3 layers (nds/payload/difficulty_rules.c):
  // - Base BB2 v1.1.0 & Vol. I: identical Base Unova caps [15,21,28,34,38,45,53,58,74,74] (no Edge EXP),
  //   then cap lifts (uncapped) post-Unova Champion.
  // - Unwritten: reshaped 16-badge Edge EXP curve [13..62] -> Johto [66..80, 87, 90, 95].
  const baseUnovaCaps = [15, 21, 28, 34, 38, 45, 53, 58, 74, 74] as const;

  const baseLevelPath = baseUnovaCaps
    .map((lv, i) => `${i === 0 ? 'M' : 'L'} ${xPos(i).toFixed(1)} ${yLevel(lv).toFixed(1)}`)
    .join(' ');
  const vol2LevelPath = stops
    .map((s, i) => `${i === 0 ? 'M' : 'L'} ${xPos(i).toFixed(1)} ${yLevel(s.cap).toFixed(1)}`)
    .join(' ');
  const vol2LevelArea = `${vol2LevelPath} L ${xPos(stops.length - 1).toFixed(1)} ${(padT + plotH).toFixed(1)} L ${xPos(0).toFixed(1)} ${(padT + plotH).toFixed(1)} Z`;

  // Exact binary-verified Base BB2 v1.1.0 & Vol. I boss EVs from a/0/9/2[1272..1328]:
  // - Base & Vol. I Challenge: 508 EVs starting at Gym 1 Cheren (tr_764..771, Iris tr_776),
  //   0 EVs on Ghetsis (tr_345) and all Johto Gyms/Lance (not in AL[4] 57-boss table), then 508 at Red (tr_834).
  // - Base & Vol. I Normal: 0 EVs on Unova/Johto Gyms & League (tr_341 Iris slots are 0), then 508 at Red (tr_834).
  const baseChallengeEvs = [508, 508, 508, 508, 508, 508, 508, 508, 0, 508, 0, 0, 0, 0, 0, 0, 0, 0, 508] as const;
  const baseNormalEvs = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 508] as const;

  const seriesPath = (values: ReadonlyArray<number>, yFn: (v: number) => number) =>
    values.map((v, i) => `${i === 0 ? 'M' : 'L'} ${xPos(i).toFixed(1)} ${yFn(v).toFixed(1)}`).join(' ');

  const baseChallengeEvPath = seriesPath(baseChallengeEvs, yEv);
  const baseNormalEvPath = seriesPath(baseNormalEvs, yEv);
  const evPath = (key: 'easyEv' | 'normalEv' | 'challengeEv') =>
    stops.map((s, i) => `${i === 0 ? 'M' : 'L'} ${xPos(i).toFixed(1)} ${yEv(s[key]).toFixed(1)}`).join(' ');

  const act2Start = stops.findIndex((s) => s.dynamic);
  const act2End = stops.reduce((last, s, i) => (s.dynamic ? i : last), -1);
  const johtoStart = stops.findIndex((s) => s.region === 'Johto');
  const labeledStops = new Set(['Cheren', 'Burgh', 'Clay', 'Drayden', 'Iris', 'Chuck', 'Act II #3', 'Lance', 'Red']);

  const band = required(data.bstBins.find((bin) => bin.label === '520–559'));
  const arbok = required(data.examples.find((entry) => entry.name === 'Arbok'));
  const builds = [
    { name: 'Black 2', kit: arbok.before },
    { name: 'Unwritten', kit: arbok.after },
  ];
  const toneBarClass: Record<'muted' | 'amber' | 'sky' | 'emerald', string> = {
    muted: 'bg-muted-foreground/45',
    amber: 'bg-[var(--milestone-fg)]',
    sky: 'bg-[var(--info-fg)]',
    emerald: 'bg-[var(--success-fg)]',
  };
</script>

<div class="charts-grid grid grid-cols-1 lg:grid-cols-2 gap-4 items-stretch">
  <!-- Chart 1: Move & TM Layer Progression (Retail -> Base -> Vol. I -> Unwritten) -->
  <figure class="chart-card rounded-[8px] border border-border bg-[var(--card)] p-4 sm:p-5 m-0 flex flex-col">
    <div class="flex flex-col gap-3.5 flex-1">
      <header class="flex items-start justify-between gap-3 flex-wrap">
        <div>
          <div class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-[var(--info-fg)]">
            Base v1.1.0 · Vol. I · Unwritten
          </div>
          <h3 class="m-0 mt-0.5 text-[15px] font-bold text-foreground tracking-tight">
            Where Moves &amp; TMs Actually Come From
          </h3>
        </div>
        <span class="font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-muted-foreground">
          559 · 758 · 822 moves
        </span>
      </header>

      <div class="flex flex-col gap-3">
        {#each MOVE_EXPANSION_STEPS as step (step.id)}
          {@const pct = Math.round((step.moves / 850) * 100)}
          <div class="flex flex-col gap-1">
            <div class="flex items-baseline justify-between gap-2 text-xs">
              <div class="min-w-0">
                <strong class="font-semibold text-foreground">{step.label}</strong>
                <span class="ml-1.5 text-[11px] text-muted-foreground">{step.sublabel}</span>
              </div>
              <div class="font-mono text-[11px] font-semibold text-foreground tabular-nums shrink-0">
                {step.moves} moves · {step.tms} TMs
              </div>
            </div>
            <div class="h-2.5 w-full rounded-[3px] bg-[var(--background)] border border-border/80 overflow-hidden">
              <div class={`h-full rounded-[2px] ${toneBarClass[step.tone]}`} style={`width:${pct}%`}></div>
            </div>
            <div class="flex items-center justify-between gap-2 font-mono text-[10px] text-muted-foreground">
              <span>{step.deltaMoves}</span>
              <span>{step.deltaTms}</span>
            </div>
          </div>
        {/each}
      </div>
    </div>

    <figcaption class="m-0 mt-4 pt-3 border-t border-border/80 text-[11.5px] leading-relaxed text-muted-foreground">
      Base and Vol. I share the same 758 moves and 194 TMs. The same Pokémon can learn them in both editions. Unwritten
      adds 63 distinct moves across 64 slots and five TMs (TM195–TM199) from Definitive Edition. It also changes how 301
      moves work and adds 1,081 new combinations of Pokémon and TMs.
    </figcaption>
  </figure>

  <figure class="chart-card m-0 flex flex-col gap-4 rounded-[8px] border border-border bg-card p-4 sm:p-5">
    <header>
      <div class="font-mono text-[10px] font-bold tracking-widest text-[var(--success-fg)] uppercase">
        {story('snake')}
      </div>
      <h3 class="m-0 mt-1 text-[16px] font-bold text-foreground">{story('favorite')}</h3>
    </header>
    <div class="grid grid-cols-2 gap-px overflow-hidden rounded-md border border-border bg-border">
      {#each builds as build (build.name)}
        <div class="flex flex-col gap-1 bg-background p-3 text-xs text-muted-foreground">
          <b>{build.name}</b><strong class="text-base text-foreground">{build.kit.types}</strong>
          <span>{build.kit.abilities}</span>
        </div>
      {/each}
    </div>
    <p class="m-0 text-sm leading-relaxed text-muted-foreground">{story('arbok')}</p>
    <div class="mt-auto grid gap-2 border-t border-border pt-3 text-xs">
      <strong>{story('band')}</strong>
      {#each [{ label: story('original'), count: band.before }, { label: 'Unwritten', count: band.after }] as row (row.label)}
        <div class="grid grid-cols-[4rem_1fr_2rem] items-center gap-2 font-mono tabular-nums">
          {row.label}
          <div class="rounded-sm bg-muted">
            <div
              class={['h-2 rounded-sm', row.label === 'Unwritten' ? 'bg-[var(--success-fg)]' : 'bg-muted-foreground']}
              style:width={(100 * row.count) / Math.max(band.before, band.after) + '%'}
            ></div>
          </div>
          <b>{row.count}</b>
        </div>
      {/each}
    </div>
  </figure>

  <!-- Chart 3: Full-Width 16-Badge Level Cap & EV Comparison across Base, Vol. I & Pokémon Unwritten -->
  <figure
    id="features-badges"
    class="chart-card scroll-mt-[calc(var(--topbar-h)+60px)] lg:col-span-2 rounded-[8px] border border-border bg-[var(--card)] p-4 sm:p-5 m-0 flex flex-col"
  >
    <div class="flex flex-col gap-3 flex-1">
      <header class="flex items-start justify-between gap-3 flex-wrap">
        <div>
          <div class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-[var(--milestone-fg)]">
            Base v1.1.0 · Vol. I · Unwritten · Unova &amp; Johto Curve
          </div>
          <h3 class="m-0 mt-0.5 text-[15px] font-bold text-foreground tracking-tight grid">
            <span
              class={['col-start-1 row-start-1', curveTab !== 'levels' && 'invisible pointer-events-none select-none']}
              aria-hidden={curveTab !== 'levels'}
            >
              {story('johto')}
            </span>
            <span
              class={['col-start-1 row-start-1', curveTab !== 'ev' && 'invisible pointer-events-none select-none']}
              aria-hidden={curveTab !== 'ev'}
            >
              {story('ev')}
            </span>
          </h3>
        </div>

        <div
          class="inline-flex rounded-[6px] border border-border bg-[var(--background)] p-0.5"
          role="tablist"
          aria-label="Campaign chart mode"
        >
          <button
            type="button"
            role="tab"
            aria-selected={curveTab === 'levels'}
            class={[
              'px-2.5 py-1 rounded-[4px] font-mono text-[11px] font-semibold transition-colors cursor-pointer border-0',
              curveTab === 'levels'
                ? 'bg-[var(--surface-elevated)] text-foreground'
                : 'bg-transparent text-muted-foreground hover:text-foreground',
            ]}
            onclick={() => (curveTab = 'levels')}
          >
            Level Caps
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={curveTab === 'ev'}
            class={[
              'px-2.5 py-1 rounded-[4px] font-mono text-[11px] font-semibold transition-colors cursor-pointer border-0',
              curveTab === 'ev'
                ? 'bg-[var(--surface-elevated)] text-foreground'
                : 'bg-transparent text-muted-foreground hover:text-foreground',
            ]}
            onclick={() => (curveTab = 'ev')}
          >
            Boss EVs
          </button>
        </div>
      </header>

      <div class="w-full overflow-x-auto">
        <svg
          viewBox={`0 0 ${chartW} ${chartH}`}
          class="w-full min-w-[540px] h-auto block"
          role="img"
          aria-label={curveTab === 'levels'
            ? 'Level cap curve comparing Base BB2 v1.1.0 and Vol. I (identical Unova caps 15 to 74 with no Edge EXP, then uncapped in Johto) against Unwritten (Edge EXP caps 13 to 62 then Johto 66 to 95)'
            : 'Boss EV scaling comparing Base BB2 v1.1.0 and Vol. I (508 EVs on Unova Challenge Gyms and Iris, 0 on Ghetsis and Johto Gyms/Lance, 508 on Red) against Unwritten Normal and Challenge modes'}
        >
          <!-- Region & Dynamic Act II Shading (labels live cleanly above padT so curves never collide) -->
          {#if johtoStart >= 0}
            <rect
              x={xPos(johtoStart) - 8}
              y={padT}
              width={padL + plotW - (xPos(johtoStart) - 8)}
              height={plotH}
              fill="color-mix(in oklch, var(--info-fg) 6%, transparent)"
            />
            <line
              x1={xPos(johtoStart) - 8}
              y1={padT - 10}
              x2={xPos(johtoStart) - 8}
              y2={padT + plotH}
              stroke="color-mix(in oklch, var(--info-fg) 28%, transparent)"
              stroke-dasharray="3 3"
            />
            <text
              x={padL + 2}
              y={16}
              fill="var(--muted-foreground)"
              font-size="9.5"
              font-weight="700"
              font-family="var(--font-mono)"
            >
              UNOVA (8 BADGES + LEAGUE)
            </text>
            <text
              x={xPos(johtoStart) - 4}
              y={16}
              fill="var(--info-fg)"
              font-size="9.5"
              font-weight="700"
              font-family="var(--font-mono)"
            >
              JOHTO (8 BADGES + RED)
            </text>
          {/if}

          {#if act2Start >= 0 && act2End >= act2Start}
            <rect
              x={xPos(act2Start) - 6}
              y={padT}
              width={xPos(act2End) - xPos(act2Start) + 12}
              height={plotH}
              fill="color-mix(in oklch, var(--primary) 10%, transparent)"
            />
            <text
              x={(xPos(act2Start) + xPos(act2End)) / 2}
              y={34}
              text-anchor="middle"
              fill="var(--milestone-fg)"
              font-size="9.5"
              font-weight="700"
              font-family="var(--font-mono)"
            >
              ACT II DYNAMIC (72–80)
            </text>
          {/if}

          {#if curveTab === 'levels'}
            {#each [20, 40, 60, 80, 100] as tick (tick)}
              <line
                x1={padL}
                y1={yLevel(tick)}
                x2={padL + plotW}
                y2={yLevel(tick)}
                stroke="color-mix(in oklch, var(--border) 80%, transparent)"
                stroke-dasharray="3 3"
              />
              <text
                x={padL - 8}
                y={yLevel(tick) + 3.5}
                text-anchor="end"
                fill="var(--muted-foreground)"
                font-size="10"
                font-family="var(--font-mono)"
              >
                {tick}
              </text>
            {/each}

            <!-- Unwritten shaded area + line -->
            <path d={vol2LevelArea} fill="color-mix(in oklch, var(--success-fg) 12%, transparent)" />
            <!-- Base BB2 v1.1.0 & Vol. I shared Unova hard caps (sky + amber dashed overlay) -->
            <path d={baseLevelPath} fill="none" stroke="var(--info-fg)" stroke-width="2.2" />
            <path
              d={baseLevelPath}
              fill="none"
              stroke="var(--milestone-fg)"
              stroke-width="2.2"
              stroke-dasharray="6 4"
            />
            <!-- Unwritten full Edge EXP curve (emerald) -->
            <path d={vol2LevelPath} fill="none" stroke="var(--success-fg)" stroke-width="2.6" />

            {#each stops as stop, i (stop.name)}
              {@const cx = xPos(i)}
              {@const cyVol2 = yLevel(stop.cap)}
              {@const baseLv = baseUnovaCaps[i]}
              {#if baseLv !== undefined}
                <circle
                  {cx}
                  cy={yLevel(baseLv)}
                  r={labeledStops.has(stop.name) ? 3 : 2}
                  fill="var(--milestone-fg)"
                  stroke="var(--card)"
                  stroke-width="1"
                />
              {/if}
              <circle
                {cx}
                cy={cyVol2}
                r={labeledStops.has(stop.name) ? 4 : 2.5}
                fill={stop.dynamic ? 'var(--milestone-fg)' : 'var(--success-fg)'}
                stroke="var(--card)"
                stroke-width="1.5"
              />
              {#if labeledStops.has(stop.name)}
                <text
                  x={cx}
                  y={cyVol2 + 14}
                  text-anchor="middle"
                  fill="var(--success-fg)"
                  font-size="9.5"
                  font-weight="700"
                  font-family="var(--font-mono)"
                >
                  {stop.cap}
                </text>
                {#if stop.name === 'Iris' && baseLv !== undefined}
                  <text
                    x={cx}
                    y={yLevel(baseLv) - 8}
                    text-anchor="middle"
                    fill="var(--milestone-fg)"
                    font-size="9"
                    font-weight="700"
                    font-family="var(--font-mono)"
                  >
                    {baseLv}
                  </text>
                {/if}
                <text
                  x={cx}
                  y={padT + plotH + 18}
                  text-anchor="middle"
                  fill="var(--muted-foreground)"
                  font-size="10"
                  font-family="var(--font-mono)"
                >
                  {stop.name}
                </text>
              {/if}
            {/each}
          {:else}
            {#each [0, 128, 256, 384, 508] as tick (tick)}
              <line
                x1={padL}
                y1={yEv(tick)}
                x2={padL + plotW}
                y2={yEv(tick)}
                stroke="color-mix(in oklch, var(--border) 80%, transparent)"
                stroke-dasharray="3 3"
              />
              <text
                x={padL - 8}
                y={yEv(tick) + 3.5}
                text-anchor="end"
                fill="var(--muted-foreground)"
                font-size="10"
                font-family="var(--font-mono)"
              >
                {tick}
              </text>
            {/each}

            <!-- Base v1.1.0 & Vol. I Challenge (508 EVs Gym 1..Iris, 0 on Ghetsis & Johto Gyms/Lance, 508 Red) -->
            <path
              d={baseChallengeEvPath}
              fill="none"
              stroke="var(--milestone-fg)"
              stroke-width="2.2"
              stroke-dasharray="6 4"
            />
            <!-- Base v1.1.0 & Vol. I Normal (0 EVs until 508 cliff at Red) -->
            <path
              d={baseNormalEvPath}
              fill="none"
              stroke="var(--muted-foreground)"
              stroke-width="1.8"
              stroke-dasharray="3 4"
              opacity="0.85"
            />
            <!-- Unwritten Normal -->
            <path d={evPath('normalEv')} fill="none" stroke="var(--info-fg)" stroke-width="2.2" />
            <!-- Unwritten Challenge -->
            <path d={evPath('challengeEv')} fill="none" stroke="var(--success-fg)" stroke-width="2.6" />

            {#each stops as stop, i (stop.name)}
              {#if labeledStops.has(stop.name)}
                <circle cx={xPos(i)} cy={yEv(stop.normalEv)} r="3" fill="var(--info-fg)" />
                <circle cx={xPos(i)} cy={yEv(stop.challengeEv)} r="3.5" fill="var(--success-fg)" />
                <text
                  x={xPos(i)}
                  y={padT + plotH + 18}
                  text-anchor="middle"
                  fill="var(--muted-foreground)"
                  font-size="10"
                  font-family="var(--font-mono)"
                >
                  {stop.name}
                </text>
              {/if}
            {/each}
          {/if}
        </svg>
      </div>
    </div>

    <figcaption
      class="m-0 mt-4 pt-3 border-t border-border/80 grid text-[11.5px] leading-relaxed text-muted-foreground"
    >
      <div
        class={[
          'col-start-1 row-start-1 flex items-center justify-between gap-3 flex-wrap',
          curveTab !== 'levels' && 'invisible pointer-events-none select-none',
        ]}
        aria-hidden={curveTab !== 'levels'}
      >
        <span>
          {story('curve')}
        </span>
        <span class="inline-flex items-center gap-3 flex-wrap font-mono text-[10px]">
          <span class="inline-flex items-center gap-1">
            <i class="inline-block w-3.5 border-t-2 border-dashed border-[var(--milestone-fg)]"></i>Base &amp; Vol. I
            (no Edge EXP)
          </span>
          <span class="inline-flex items-center gap-1">
            <i class="inline-block w-3.5 border-t-2 border-[var(--success-fg)]"></i>Unwritten (Edge EXP)
          </span>
        </span>
      </div>
      <div
        class={[
          'col-start-1 row-start-1 flex items-center justify-between gap-3 flex-wrap',
          curveTab !== 'ev' && 'invisible pointer-events-none select-none',
        ]}
        aria-hidden={curveTab !== 'ev'}
      >
        <span>
          {story('evBody')}
        </span>
        <span class="inline-flex items-center gap-3 flex-wrap font-mono text-[10px]">
          <span class="inline-flex items-center gap-1">
            <i class="inline-block w-3.5 border-t-2 border-dashed border-[var(--milestone-fg)]"></i>Base &amp; Vol. I
            Challenge
          </span>
          <span class="inline-flex items-center gap-1">
            <i class="inline-block w-3.5 border-t-2 border-dotted border-muted-foreground"></i>Base &amp; Vol. I Normal
          </span>
          <span class="inline-flex items-center gap-1">
            <i class="inline-block w-3.5 border-t-2 border-[var(--info-fg)]"></i>Unwritten Normal
          </span>
          <span class="inline-flex items-center gap-1">
            <i class="inline-block w-3.5 border-t-2 border-[var(--success-fg)]"></i>Unwritten Challenge
          </span>
        </span>
      </div>
    </figcaption>
  </figure>
</div>
