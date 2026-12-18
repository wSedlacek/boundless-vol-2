<script lang="ts">
  import { axis, games, labels, measures } from '$lib/methodology-comparison';
  let metric = $state(0);
  let selected = $state(1);
  let plotWidth = $state(500);
  const height = 392;
  const x = $derived(axis('route', metric));
  const y = $derived(axis('boss', metric));
  const dots = $derived(labels(x.positions, y.positions, plotWidth, height));
  const selectedGame = $derived(games[selected]!);
  const format = (n: number) => n.toFixed(2);
  const summary = (i: number) =>
    games[i]!.name +
    ' · Routes ' +
    format(games[i]!.route[metric]!) +
    ' · Milestones ' +
    format(games[i]!.boss[metric]!);
</script>

<div class="rounded-xl border border-solid border-border bg-card min-w-0 p-3 sm:p-5">
  <h3>Where does each game put the pressure?</h3>
  <p class="pt-2 text-sm">
    Moving right means more pressure on routes. Moving up means more at milestones. The dashed lines mark the middle of
    the comparison games on each axis. Pick a number or a name to inspect a game.
  </p>
  <div class="options">
    {#each measures as label, i (label)}
      <button type="button" aria-pressed={metric === i} onclick={() => (metric = i)}>{label}</button>
    {/each}
  </div>
  <div class="chart">
    <div class="min-w-0">
      <div class="axis">↑ Milestones</div>
      <div class="plot" bind:clientWidth={plotWidth} style:height={height + 'px'}>
        <div class="shade" style:width={x.split + '%'} style:height={100 - y.split + '%'}></div>
        <div class="shade opposite" style:width={100 - x.split + '%'} style:height={y.split + '%'}></div>
        <div class="cross vertical" style:left={x.split + '%'}></div>
        <div class="cross horizontal" style:bottom={y.split + '%'}></div>
        {#each x.ticks as tick, i (i)}
          <span class="tick bottom" style:left={6 + 22 * i + '%'}>{format(tick)}</span>
          <span class="tick left" style:bottom={6 + 22 * i + '%'}>{format(y.ticks[i]!)}</span>
        {/each}
        <svg width="100%" {height} aria-hidden="true">
          {#each dots as point, i (i)}
            <line
              x1={x.positions[i] + '%'}
              y1={100 - y.positions[i]! + '%'}
              x2={point.x}
              y2={point.y}
              stroke="currentColor"
            />
            <circle cx={x.positions[i] + '%'} cy={100 - y.positions[i]! + '%'} r="3" fill="currentColor" />
          {/each}
        </svg>
        {#each dots as point, i (i)}
          <button
            type="button"
            class="point"
            class:ours={games[i]!.ours}
            class:baseline={games[i]!.baseline}
            aria-pressed={selected === i}
            aria-label={summary(i)}
            title={summary(i)}
            style:left={point.x + 'px'}
            style:top={point.y + 'px'}
            onclick={() => (selected = i)}
          >
            {i + 1}
          </button>
        {/each}
      </div>
      <div class="axis text-right">Routes →</div>
      <div class="text-xs text-muted-foreground text-center tabular-nums mt-2">
        Reference medians · Routes {format(x.median)} · Milestones {format(y.median)}
      </div>
    </div>
    <div class="key">
      {#each games as game, i (game.name)}
        <button type="button" aria-pressed={selected === i} onclick={() => (selected = i)}>
          <b class:ours={game.ours} class:baseline={game.baseline}>{i + 1}</b><span>{game.name}</span>
        </button>
      {/each}
    </div>
  </div>
  <div class="readout" aria-live="polite">
    <div class="grid">
      {#each games as game, i (game.name)}
        <b class="row-start-1 col-start-1" class:invisible={selected !== i}>{game.name}</b>
      {/each}
    </div>
    {#each ['Routes', 'Milestones'] as label, i (label)}
      {@const score = (i === 0 ? selectedGame.route : selectedGame.boss)[metric]!}
      {@const median = i === 0 ? x.median : y.median}
      <div class="grid">
        {#each ['Below', 'At or above'] as relation, j (relation)}
          <span class="row-start-1 col-start-1" class:invisible={score >= median !== (j === 1)}>
            <span class="block">{label}</span> <b class="block text-xl">{format(score)}</b>
            <span class="text-muted-foreground">{relation} median</span>
          </span>
        {/each}
      </div>
    {/each}
  </div>
  <p class="pt-3 text-sm">
    <b>Redux and Boundless Black 2.</b> Both Redux modes land in the upper left on team pressure. Boundless Black 2 has larger
    parties on average both on routes and at milestones. Redux Challenge gives a higher share of milestone Pokémon held items
    and pivot moves, but its smaller parties still score lower overall.
  </p>
  <footer class="mt-3 grid gap-2 border-t border-border pt-3">
    <p>
      <strong>How we calculate pressure.</strong> Each opposing Pokémon scores one point, plus one each for a held item, a
      priority move and a pivot move. We average the total per fight using the rounded figures below. Protect counts as priority.
      A Berry and a Life Orb each count once.
    </p>
    <p>
      The score cannot predict losses. It leaves out levels, AI, move strength, available encounters, healing and which
      battles you can skip.
    </p>
    <p>
      Each external mode with both samples counts once toward the medians. We exclude Redux, Boundless Black 2 and
      Emerald Kaizo, which has only route data. Axes adjust to the selected measure and may start above zero.
    </p>
  </footer>
</div>

<style>
  .chart {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(245px, 33%);
    gap: 24px;
    align-items: center;
  }
  .axis {
    font-size: var(--method-label);
    font-weight: 700;
    margin-left: 40px;
  }
  .plot {
    margin: 7px 5px 26px 40px;
    position: relative;
    border: 1px solid var(--line);
    border-radius: 8px;
    background: color-mix(in srgb, #0284c7 5%, var(--card));
  }
  .shade,
  .cross,
  svg,
  .tick,
  .point {
    position: absolute;
  }
  .shade {
    top: 0;
    left: 0;
    background: color-mix(in srgb, #f59e0b 12%, var(--card));
  }
  .opposite {
    inset: auto 0 0 auto;
    background: color-mix(in srgb, #0d9488 9%, var(--card));
  }
  .cross {
    opacity: 0.65;
  }
  .vertical {
    height: 100%;
    border-left: 1px dashed currentColor;
  }
  .horizontal {
    width: 100%;
    border-top: 1px dashed currentColor;
  }
  .tick {
    font-size: 0.75rem;
    font-variant-numeric: tabular-nums;
    color: var(--muted);
  }
  .bottom {
    top: calc(100% + 4px);
    transform: translateX(-50%);
  }
  .left {
    right: calc(100% + 6px);
    transform: translateY(50%);
  }
  button {
    background: transparent;
    border: 0;
    color: inherit;
    font: inherit;
    cursor: pointer;
    padding: 0;
  }
  .point,
  .key b {
    display: grid;
    place-items: center;
    border-radius: 50%;
    font-size: 12px;
    font-weight: 800;
    width: 24px;
    height: 24px;
    background: #0369a1;
    color: white;
  }
  .point {
    transform: translate(-50%, -50%);
  }
  .baseline,
  .key b.baseline {
    background: #0f766e;
  }
  .ours,
  .key b.ours {
    background: #fbbf24;
    color: #0f172a;
  }
  .point[aria-pressed='true'] {
    box-shadow:
      0 0 0 2px var(--card),
      0 0 0 4px var(--ink);
    z-index: 1;
  }
  .key {
    display: grid;
    gap: 2px;
  }
  .key button {
    display: grid;
    grid-template-columns: 24px 1fr;
    text-align: left;
    align-items: center;
    gap: 10px;
    font-size: var(--method-label);
    padding: 5px;
    border-radius: 7px;
  }
  .options {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    margin: 14px 0;
  }
  .options button {
    padding: 7px 10px;
    background: color-mix(in srgb, var(--line) 55%, var(--card));
    border-radius: 7px;
    font-size: var(--method-control);
    font-weight: 700;
    border: 1px solid var(--line);
  }
  .options button[aria-pressed='true'] {
    background: #fbbf24;
    color: #0f172a;
  }
  .key button[aria-pressed='true'],
  .key button:hover,
  .readout {
    background: color-mix(in srgb, var(--line) 55%, var(--card));
  }
  .readout {
    display: grid;
    grid-template-columns: 1.25fr 1fr 1fr;
    align-items: center;
    gap: 12px;
    margin-top: 16px;
    border-radius: 10px;
    padding: 12px;
    font-size: var(--method-control);
    font-variant-numeric: tabular-nums;
  }
  .readout > div + div {
    font-size: var(--method-label);
    border-left: 1px solid var(--line);
    padding-left: 12px;
  }
  @media (max-width: 640px) {
    .readout {
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      align-items: start;
    }
    .readout > div:first-child {
      grid-column: 1/-1;
    }
    .readout > div:nth-child(2) {
      border: 0;
      padding: 0;
    }
  }
  @media (max-width: 800px) {
    .chart {
      grid-template-columns: minmax(0, 1fr);
      gap: 12px;
    }
    .key {
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 155px), 1fr));
    }
  }
</style>
